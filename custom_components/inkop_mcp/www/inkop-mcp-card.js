class InkopMcpCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.list = null;
    this.units = [];
    this.selected = null;
    this.searchVersion = 0;
    this.busy = false;
  }

  setConfig(config) {
    if (!config.api_url) throw new Error('Ange api_url för inköpslistan');
    let url;
    try { url = new URL(config.api_url); } catch { throw new Error('Ange en giltig api_url'); }
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) throw new Error('Ange en HTTP- eller HTTPS-adress utan inloggningsuppgifter');
    url.pathname = url.pathname.replace(/\/+$/, '').replace(/\/api$/, '');
    this.base = url.href.replace(/\/$/, '');
    const seconds = Number(config.refresh_interval ?? 30);
    if (!Number.isFinite(seconds) || seconds < 10) throw new Error('refresh_interval måste vara minst 10 sekunder');
    this.interval = seconds * 1000;
    if (this.isConnected) this.start();
  }

  set hass(value) { this._hass = value; }
  getCardSize() { return 4; }
  connectedCallback() { if (this.base) this.start(); }
  disconnectedCallback() { clearInterval(this.timer); clearTimeout(this.searchTimer); this.searchVersion++; }

  start() {
    clearInterval(this.timer);
    this.load(true);
    this.timer = setInterval(() => this.load(false), this.interval);
  }

  async request(path, options = {}) {
    const headers = options.body ? { 'Content-Type': 'application/json' } : {};
    const response = await fetch(`${this.base}/api${path}`, { ...options, headers });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(typeof body.detail === 'string' ? body.detail : `Fel ${response.status}`);
    }
    return response.status === 204 ? null : response.json();
  }

  async load(force) {
    if (!force && (this.busy || this.shadowRoot.querySelector('form')?.contains(this.shadowRoot.activeElement))) return;
    try {
      const [list, units] = await Promise.all([this.request('/lists/active'), this.request('/units')]);
      if (!Array.isArray(list.items) || !Array.isArray(units)) throw new Error('Ogiltigt svar från inköpslistan');
      if (!force && (this.busy || this.shadowRoot.querySelector('form')?.contains(this.shadowRoot.activeElement))) return;
      this.list = list;
      this.units = units;
      this.render();
    } catch (error) {
      if (!this.shadowRoot.querySelector('ha-card')) this.render();
      this.showError(error.message || 'Kunde inte nå inköpslistan');
    }
  }

  showError(message) { this.shadowRoot.querySelector('.error').textContent = message; }

  async perform(path, method, data) {
    if (this.busy) return;
    this.busy = true;
    this.shadowRoot.querySelector('.submit').disabled = true;
    this.showError('');
    try {
      await this.request(path, { method, ...(data ? { body: JSON.stringify(data) } : {}) });
      this.selected = null;
      await this.load(true);
    } catch (error) { this.showError(error.message || 'Något gick fel'); }
    finally {
      this.busy = false;
      const button = this.shadowRoot.querySelector('.submit');
      if (button) button.disabled = !this.units.length;
    }
  }

  render() {
    const root = this.shadowRoot;
    clearTimeout(this.searchTimer);
    this.searchVersion++;
    root.innerHTML = `<style>
      ha-card{padding:18px;color:var(--primary-text-color)}h2{font-size:20px;margin:0 0 14px}p{color:var(--secondary-text-color)}
      .row{display:flex;align-items:center;gap:8px;padding:8px 0;border-bottom:1px solid var(--divider-color)}.label{flex:1;min-width:0}.checked{text-decoration:line-through;opacity:.6}.kind{display:block;font-size:11px;color:var(--secondary-text-color)}
      form{display:grid;grid-template-columns:minmax(0,1fr) 65px 75px auto;gap:6px;margin-top:15px;align-items:end}label{font-size:11px;color:var(--secondary-text-color);min-width:0}input,select,button{font:inherit;min-width:0;border:1px solid var(--divider-color);border-radius:6px;background:var(--card-background-color);color:var(--primary-text-color);padding:8px;box-sizing:border-box}input,select{display:block;width:100%;margin-top:4px}button{cursor:pointer}button:disabled{opacity:.55;cursor:default}.item-check{width:34px;flex:none}.remove{border:0;font-size:20px;padding:4px}.amount{white-space:nowrap}.error{color:var(--error-color,#b23b32);font-size:13px}.hint{font-size:12px;margin:7px 0 0}.name-field{position:relative}.results{position:absolute;z-index:3;left:0;right:0;max-height:200px;overflow:auto;background:var(--card-background-color);box-shadow:0 8px 20px #0003}.result{display:block;width:100%;text-align:left;border-radius:0}.result small{display:block;color:var(--secondary-text-color)}
      @media(max-width:480px){form{grid-template-columns:1fr 1fr auto}.name-field{grid-column:1/-1}}
    </style><ha-card><h2>Inköpslista</h2><div class="content"></div><p class="error" role="alert"></p><form>
      <label class="name-field">Produkt eller fritext<input name="name" placeholder="T.ex. mjölk" autocomplete="off" required maxlength="200"><div class="results"></div></label>
      <label>Antal<input name="quantity" type="number" min="0.001" max="100000000" step="any" value="1" required></label>
      <label>Enhet<select name="unit" required></select></label><button class="submit" type="submit">Lägg till</button>
      </form><p class="hint" hidden></p></ha-card>`;
    const content = root.querySelector('.content');
    if (!this.list) content.textContent = 'Hämtar listan …';
    else if (!this.list.items.length) content.textContent = 'Listan är tom.';
    for (const item of this.list?.items || []) {
      const row = document.createElement('div'); row.className = 'row';
      const check = document.createElement('button'); check.type = 'button'; check.className = 'item-check';
      check.textContent = item.is_checked ? '✓' : '○';
      check.setAttribute('aria-label', item.is_checked ? 'Markera som ej klar' : 'Markera som klar');
      check.setAttribute('aria-pressed', String(item.is_checked));
      check.addEventListener('click', () => this.perform(`/items/${item.id}`, 'PATCH', { is_checked: !item.is_checked }));
      const label = document.createElement('span'); label.className = 'label';
      const name = document.createElement('strong'); name.textContent = item.product?.name || item.free_text; if (item.is_checked) name.className = 'checked';
      const kind = document.createElement('small'); kind.className = 'kind'; kind.textContent = item.product ? `${item.product.is_favorite ? '★ Favorit' : 'Produkt'}${item.product.brand ? ' · ' + item.product.brand : ''}` : 'Fritext';
      label.append(name, kind);
      const amount = document.createElement('span'); amount.className = 'amount'; amount.textContent = `${item.quantity} ${item.unit}`;
      const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'remove'; remove.textContent = '×'; remove.setAttribute('aria-label', `Ta bort ${name.textContent}`);
      remove.addEventListener('click', () => this.perform(`/items/${item.id}`, 'DELETE'));
      row.append(check, label, amount, remove); content.append(row);
    }
    const form = root.querySelector('form');
    const input = form.elements.name, quantity = form.elements.quantity, unit = form.elements.unit;
    for (const entry of this.units) { const option = document.createElement('option'); option.value = entry.name; option.textContent = entry.name; unit.append(option); }
    if (this.units.some(entry => entry.name === 'st')) unit.value = 'st';
    root.querySelector('.submit').disabled = !this.units.length;
    const results = root.querySelector('.results');
    const hint = root.querySelector('.hint');
    input.addEventListener('input', () => {
      this.selected = null; unit.disabled = false; hint.hidden = true; results.replaceChildren();
      clearTimeout(this.searchTimer); const version = ++this.searchVersion; const query = input.value.trim();
      if (!query) return;
      this.searchTimer = setTimeout(async () => {
        try {
          const products = await this.request('/products?q=' + encodeURIComponent(query));
          if (version !== this.searchVersion) return;
          for (const product of products) {
            const option = document.createElement('button'); option.type = 'button'; option.className = 'result';
            const title = document.createElement('strong'); title.textContent = `${product.is_favorite ? '★ ' : ''}${product.name}`;
            const subtitle = document.createElement('small'); subtitle.textContent = [product.brand, `${product.quantity} ${product.unit}`].filter(Boolean).join(' · ');
            option.append(title, subtitle);
            option.addEventListener('click', () => {
              this.selected = product; this.searchVersion++; input.value = product.name;
              const hasPieces = this.units.some(entry => entry.name === 'st');
              if (hasPieces) { unit.value = 'st'; unit.disabled = true; }
              else if (this.units.some(entry => entry.name === product.unit)) unit.value = product.unit;
              hint.textContent = hasPieces ? `Antal förpackningar (1 st = ${product.quantity} ${product.unit})` : 'Enheten st saknas; välj en tillgänglig enhet.';
              hint.hidden = false; results.replaceChildren(); quantity.focus();
            });
            results.append(option);
          }
        } catch (error) { if (version === this.searchVersion) this.showError(error.message); }
      }, 100);
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      const name = input.value.trim();
      if (!name || !form.reportValidity()) return;
      const data = { quantity: Number(quantity.value), unit: this.selected && this.units.some(entry => entry.name === 'st') ? 'st' : unit.value };
      if (this.selected) data.product_id = this.selected.id; else data.free_text = name;
      this.perform('/lists/active/items', 'POST', data);
    });
  }
}

if (!customElements.get('inkop-mcp-card')) customElements.define('inkop-mcp-card', InkopMcpCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'inkop-mcp-card', name: 'Inköpslista MCP', description: 'Aktiv inköpslista med produktförslag' });
