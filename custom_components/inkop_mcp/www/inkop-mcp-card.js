class InkopMcpCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.selected = null;
    this.busy = false;
    this.unitsKey = '';
  }

  static getStubConfig() { return {}; }

  setConfig(config) {
    if (config.entity && (typeof config.entity !== 'string' || !config.entity.startsWith('sensor.'))) {
      throw new Error('Ange en sensor från Inköpslista MCP');
    }
    this.config = config;
    this.update();
  }

  set hass(value) { this._hass = value; this.update(); }
  getCardSize() { return 4; }

  update() {
    if (!this.config || !this._hass) return;
    if (!this.shadowRoot.querySelector('ha-card')) this.render();
    const candidates = Object.values(this._hass.states).filter(state => state.entity_id.startsWith('sensor.') && state.attributes?.inkop_mcp_entry_id);
    const entity = this.config.entity || (candidates.length === 1 ? candidates[0].entity_id : null);
    const state = entity && this._hass.states[entity];
    if (this.entity && this.entity !== entity) {
      this.selected = null;
      this.unitsKey = '';
      this.shadowRoot.querySelector('[name=unit]').disabled = false;
      this.shadowRoot.querySelector('.results').replaceChildren();
      this.shadowRoot.querySelector('.hint').hidden = true;
    }
    this.entity = entity;
    this.data = state?.attributes?.inkop_mcp_entry_id && !['unavailable', 'unknown'].includes(state.state) ? state.attributes : null;
    const content = this.shadowRoot.querySelector('.content');
    content.replaceChildren();
    if (!this.data) {
      content.textContent = candidates.length > 1 && !this.config.entity
        ? 'Flera inköpslistor finns. Ange entity i kortets konfiguration.'
        : 'Inköpslistans sensor är inte tillgänglig.';
    } else if (!this.data.items?.length) {
      content.textContent = 'Listan är tom.';
    } else {
      for (const item of this.data.items) this.addRow(content, item);
    }
    const units = this.data?.units || [];
    const unitsKey = JSON.stringify(units);
    if (unitsKey !== this.unitsKey) {
      const select = this.shadowRoot.querySelector('[name=unit]');
      const previous = select.value;
      select.replaceChildren();
      for (const entry of units) {
        const option = document.createElement('option'); option.value = entry.name; option.textContent = entry.name; select.append(option);
      }
      if (units.some(entry => entry.name === previous)) select.value = previous;
      else if (units.some(entry => entry.name === 'st')) select.value = 'st';
      this.unitsKey = unitsKey;
    }
    this.shadowRoot.querySelector('.submit').disabled = this.busy || !this.data || !units.length;
  }

  addRow(content, item) {
    const row = document.createElement('div'); row.className = 'row';
    const check = document.createElement('button'); check.type = 'button'; check.className = 'item-check';
    check.textContent = item.is_checked ? '✓' : '○';
    check.setAttribute('aria-label', item.is_checked ? 'Markera som ej klar' : 'Markera som klar');
    check.setAttribute('aria-pressed', String(item.is_checked));
    check.addEventListener('click', () => this.perform('set_checked', { id: item.id, checked: !item.is_checked }));
    const label = document.createElement('span'); label.className = 'label';
    const name = document.createElement('strong'); name.textContent = item.product?.name || item.free_text || ''; if (item.is_checked) name.className = 'checked';
    const kind = document.createElement('small'); kind.className = 'kind';
    kind.textContent = item.product ? `${item.product.is_favorite ? '★ Favorit' : 'Produkt'}${item.product.brand ? ' · ' + item.product.brand : ''}` : 'Fritext';
    label.append(name, kind);
    const amount = document.createElement('span'); amount.className = 'amount'; amount.textContent = `${item.quantity} ${item.unit}`;
    const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'remove'; remove.textContent = '×';
    remove.setAttribute('aria-label', `Ta bort ${name.textContent}`);
    remove.addEventListener('click', () => this.perform('remove_item', { id: item.id }));
    row.append(check, label, amount, remove); content.append(row);
  }

  async perform(service, data) {
    if (this.busy || !this.entity) return;
    this.busy = true;
    this.shadowRoot.querySelector('.submit').disabled = true;
    this.showError('');
    try {
      await this._hass.callService('inkop_mcp', service, { entity_id: this.entity, ...data });
      if (service === 'add_item') {
        const form = this.shadowRoot.querySelector('form');
        form.elements.name.value = ''; form.elements.quantity.value = '1'; form.elements.unit.disabled = false;
        this.selected = null; this.shadowRoot.querySelector('.hint').hidden = true;
        this.shadowRoot.querySelector('.results').replaceChildren();
      }
    } catch (error) { this.showError(error.message || 'Något gick fel'); }
    finally { this.busy = false; this.update(); }
  }

  showError(message) { this.shadowRoot.querySelector('.error').textContent = message; }

  render() {
    const root = this.shadowRoot;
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
    const form = root.querySelector('form');
    const input = form.elements.name, quantity = form.elements.quantity, unit = form.elements.unit;
    const results = root.querySelector('.results'), hint = root.querySelector('.hint');
    input.addEventListener('input', () => {
      this.selected = null; unit.disabled = false; hint.hidden = true; results.replaceChildren();
      const query = input.value.trim().toLocaleLowerCase();
      if (!query) return;
      const products = [...(this.data?.products || [])]
        .filter(product => product.name.toLocaleLowerCase().includes(query))
        .sort((a, b) => Number(b.is_favorite) - Number(a.is_favorite));
      for (const product of products) {
        const option = document.createElement('button'); option.type = 'button'; option.className = 'result';
        const title = document.createElement('strong'); title.textContent = `${product.is_favorite ? '★ ' : ''}${product.name}`;
        const subtitle = document.createElement('small'); subtitle.textContent = [product.brand, `${product.quantity} ${product.unit}`].filter(Boolean).join(' · ');
        option.append(title, subtitle);
        option.addEventListener('click', () => {
          this.selected = product; input.value = product.name;
          const hasPieces = (this.data?.units || []).some(entry => entry.name === 'st');
          if (hasPieces) { unit.value = 'st'; unit.disabled = true; }
          else if ((this.data?.units || []).some(entry => entry.name === product.unit)) unit.value = product.unit;
          hint.textContent = hasPieces ? `Antal förpackningar (1 st = ${product.quantity} ${product.unit})` : 'Enheten st saknas; välj en tillgänglig enhet.';
          hint.hidden = false; results.replaceChildren(); quantity.focus();
        });
        results.append(option);
      }
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      const name = input.value.trim();
      if (!name || !form.reportValidity()) return;
      const data = { name, quantity: Number(quantity.value), unit: unit.value };
      if (this.selected) data.product_id = this.selected.id;
      this.perform('add_item', data);
    });
  }
}

if (!customElements.get('inkop-mcp-card')) customElements.define('inkop-mcp-card', InkopMcpCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'inkop-mcp-card', name: 'Inköpslista MCP', description: 'Aktiv inköpslista med produktförslag', preview: true });
