/* صفحة المخزون — تقرأ من /api/inventory-items/ عند الاتصال بالخادم،
   وتغير كمياتها بحركات مخزون (وارد/صادر) كما يفرض الخادم. */
const InventoryPage = {
  _rows: [],
  _count: 0,
  _page: 1,
  _perPage: 10,

  init() {
    this.bindFilters();
    if (!Api.ONLINE) {
      InventoryData.init();
      this.refresh();
      return;
    }
    Session.load().then(() => {
      this.refresh();
      this.loadStats();
    });
  },

  online() {
    return Api.ONLINE;
  },

  canManage() {
    return !Api.ONLINE || Session.can('inventory.manage');
  },

  filters() {
    const compact = {};
    const q = document.getElementById('inventory-search')?.value.trim();
    const category = document.getElementById('filter-category')?.value;
    const stock = document.getElementById('filter-stock')?.value;
    if (q) compact.search = q;
    if (category) compact.category = category;
    if (stock) compact.stock = stock;
    return compact;
  },

  toView(row) {
    return {
      pk: row.id,
      id: row.sku || String(row.id),
      name: row.name,
      category: row.category,
      unit: row.unit || '',
      quantity: Number(row.quantity) || 0,
      reserved: Number(row.reserved_quantity) || 0,
      available: Number(row.available_quantity) || 0,
      minStock: Number(row.reorder_point) || 0,
      unitPrice: Number(row.unit_cost) || 0,
      location: row.location || '',
      supplier: row.supplier || '',
      lastRestock: row.last_restocked_on || '—',
      stockStatus: row.stock_status || 'normal',
    };
  },

  localFilter() {
    const { search, category, stock } = this.filters();
    const q = (search || '').toLowerCase();
    return InventoryData.list.filter(item => {
      const matchQ = !q || [item.name, item.nameAr, item.location, item.supplier]
        .some(v => (v || '').toLowerCase().includes(q));
      const matchCat = !category || item.category === category;
      const matchStock = !stock || InventoryData.getStockStatus(item) === stock;
      return matchQ && matchCat && matchStock;
    }).map(item => ({ ...item, pk: item.id, stockStatus: InventoryData.getStockStatus(item) }));
  },

  async load() {
    if (!Api.ONLINE) {
      this._rows = this.localFilter();
      this._count = this._rows.length;
      this.renderStats();
      this.renderTable();
      return;
    }
    try {
      const page = await Api.get('/api/inventory-items/',
        { page: this._page, page_size: this._perPage, ...this.filters() });
      this._rows = (page.results || []).map(row => this.toView(row));
      this._count = page.count || 0;
    } catch (error) {
      this._rows = [];
      this._count = 0;
      this._fail(error);
    }
    this.renderTable();
  },

  async loadStats() {
    if (!Api.ONLINE) return;
    const one = { page_size: 1 };
    try {
      const [total, low, out, items] = await Promise.all([
        Api.get('/api/inventory-items/', one).then(d => d.count || 0),
        Api.get('/api/inventory-items/', { ...one, stock: 'low' }).then(d => d.count || 0),
        Api.get('/api/inventory-items/', { ...one, stock: 'out' }).then(d => d.count || 0),
        Api.getAll('/api/inventory-items/', { page_size: 100 }, 500),
      ]);
      const value = items.reduce((sum, row) => sum + Number(row.quantity || 0) * Number(row.unit_cost || 0), 0);
      const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
      set('stat-total', total);
      set('stat-low', low);
      set('stat-out', out);
      set('stat-value', value.toLocaleString() + ' د.ع');
    } catch (error) {
      /* الأرقام تبقى كما هي بدل أن توهم بقيمة مخترعة */
    }
  },

  afterSave() {
    this.refresh();
    if (Api.ONLINE) this.loadStats();
  },

  refresh() {
    this._page = 1;
    this.load();
  },

  renderStats() {
    if (Api.ONLINE) return;
    const stats = InventoryData.getStats();
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-total', stats.total);
    set('stat-low', stats.lowStock);
    set('stat-out', stats.outOfStock);
    set('stat-value', stats.totalValue.toLocaleString() + ' د.ع');
  },

  bindFilters() {
    const search = document.getElementById('inventory-search');
    const category = document.getElementById('filter-category');
    const stock = document.getElementById('filter-stock');

    const apply = Utils.debounce(() => this.refresh(), 250);
    [search, category, stock].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-add-item')?.addEventListener('click', () => {
      if (!this.canManage()) return this._deny();
      this.openItemModal();
    });

    document.getElementById('btn-export-inventory')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  _deny() {
    Toast.error(I18n.t('inventory.manageRequired'));
  },

  _fail(error) {
    if (error instanceof ApiError && error.status === 403) {
      Toast.error(I18n.t('auth.noAccess'));
      return;
    }
    Toast.error(error?.message || I18n.t('common.requestFailed'));
  },

  _fieldError(error) {
    if (!(error instanceof ApiError)) return '';
    const data = error.data || {};
    const first = Object.values(data).find(v => v || v === 0);
    if (Array.isArray(first)) return String(first[0]);
    if (typeof first === 'string') return first;
    return '';
  },

  _categories() {
    const keys = [['supplies', 'categorySupplies'], ['tools', 'categoryTools'],
                  ['books', 'categoryBooks'], ['equipment', 'categoryEquipment'],
                  ['sports', 'categorySports'], ['cleaning', 'categoryCleaning']];
    return keys.map(([value, key]) => ({ value, label: I18n.t(`inventory.${key}`) }));
  },

  _getCategoryLabel(category) {
    const found = this._categories().find(c => c.value === category);
    return found ? found.label : (category || '—');
  },

  _getCategoryIcon(category) {
    const icons = {
      supplies: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
      tools: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
      books: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
      equipment: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>',
      sports: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 2a10 10 0 0 0 0 20M2 12h20"/></svg>',
      cleaning: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 21h6M6 21V10l6-6 4 4-4 6h-4"/></svg>'
    };
    return icons[category] || icons.supplies;
  },

  openItemModal(item = null) {
    const isEdit = !!item;
    const options = this._categories()
      .map(c => `<option value="${c.value}" ${item?.category === c.value ? 'selected' : ''}>${Utils.escapeHtml(c.label)}</option>`)
      .join('');
    const quantityHint = Api.ONLINE
      ? `<div class="form-group">
            <label class="form-label">${I18n.t('inventory.quantity')}</label>
            <input type="text" class="form-input" value="${item?.quantity ?? 0}" disabled />
            <div class="caption">${I18n.t('inventory.quantityByMovement')}</div>
          </div>`
      : `<div class="form-group">
            <label class="form-label form-label--required" for="item-quantity">${I18n.t('inventory.quantity')}</label>
            <input type="number" id="item-quantity" class="form-input" value="${item?.quantity ?? 0}" min="0" />
          </div>`;

    Modal.open({
      title: isEdit ? I18n.t('inventory.editItem') : I18n.t('inventory.addItem'),
      content: `
        <form id="inventory-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="item-name">${I18n.t('inventory.itemName')}</label>
            <input type="text" id="item-name" class="form-input" value="${Utils.escapeHtml(item?.name || '')}" />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="item-sku">${I18n.t('inventory.sku')}</label>
            <input type="text" id="item-sku" class="form-input" value="${Utils.escapeHtml(item?.id || '')}" ${Api.ONLINE ? '' : 'disabled'} />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="item-category">${I18n.t('inventory.category')}</label>
            <select id="item-category" class="form-select">${options}</select>
          </div>
          <div class="form-group">
            <label class="form-label" for="item-unit">${I18n.t('inventory.unit')}</label>
            <input type="text" id="item-unit" class="form-input" value="${Utils.escapeHtml(item?.unit || 'حبة')}" />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="item-min-stock">${I18n.t('inventory.minStock')}</label>
            <input type="number" id="item-min-stock" class="form-input" value="${item?.minStock ?? 10}" min="0" />
          </div>
          <div class="form-group">
            <label class="form-label" for="item-price">${I18n.t('inventory.unitPrice')}</label>
            <input type="number" id="item-price" class="form-input" value="${item?.unitPrice ?? 0}" min="0" step="0.01" />
          </div>
          ${quantityHint}
          <div class="form-group">
            <label class="form-label" for="item-location">${I18n.t('inventory.location')}</label>
            <input type="text" id="item-location" class="form-input" value="${Utils.escapeHtml(item?.location || '')}" />
          </div>
          <div class="form-group">
            <label class="form-label" for="item-supplier">${I18n.t('inventory.supplier')}</label>
            <input type="text" id="item-supplier" class="form-input" value="${Utils.escapeHtml(item?.supplier || '')}" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: isEdit ? I18n.t('common.save') : I18n.t('common.add'), type: 'primary',
          action: () => this.saveItem(item?.pk ?? item?.id ?? null, item) }
      ]
    });
  },

  async saveItem(id, item) {
    const name = document.getElementById('item-name').value.trim();
    const sku = document.getElementById('item-sku').value.trim();
    const category = document.getElementById('item-category').value;
    const unit = document.getElementById('item-unit').value.trim() || 'حبة';
    const minStock = parseInt(document.getElementById('item-min-stock').value, 10) || 0;
    const unitPrice = parseFloat(document.getElementById('item-price').value) || 0;
    const location = document.getElementById('item-location').value.trim();
    const supplier = document.getElementById('item-supplier').value.trim();

    if (!name) {
      Toast.error(I18n.t('inventory.nameRequired'));
      return;
    }
    if (Api.ONLINE && !sku) {
      Toast.error(I18n.t('inventory.skuRequired'));
      return;
    }

    if (!Api.ONLINE) {
      const data = { name, category, quantity: parseInt(document.getElementById('item-quantity')?.value, 10) || item?.quantity || 0,
        minStock, unitPrice, location, supplier, lastRestock: new Date().toISOString().split('T')[0] };
      if (id) InventoryData.update(id, data); else InventoryData.add(data);
      Toast.success(id ? I18n.t('inventory.updateSuccess') : I18n.t('inventory.addSuccess'));
      Modal.close();
      this.refresh();
      return;
    }

    const body = { name, sku, category, unit, reorder_point: minStock,
                   unit_cost: unitPrice, location, supplier };
    try {
      if (id) await Api.patch(`/api/inventory-items/${id}/`, body);
      else await Api.post('/api/inventory-items/', body);
      Modal.close();
      Toast.success(id ? I18n.t('inventory.updateSuccess') : I18n.t('inventory.addSuccess'));
      this.afterSave();
    } catch (error) {
      Toast.error(this._fieldError(error) || error?.message || I18n.t('common.requestFailed'));
    }
  },

  async allRows() {
    if (!Api.ONLINE) return this.localFilter();
    const rows = await Api.getAll('/api/inventory-items/', { page_size: 100, ...this.filters() }, 1000);
    return rows.map(row => this.toView(row));
  },

  async exportCsv() {
    let rows;
    try {
      rows = await this.allRows();
    } catch (error) {
      this._fail(error);
      return;
    }
    const table = [['الرمز', 'الاسم', 'الفئة', 'الكمية', 'المتاح', 'الحد الأدنى', 'سعر الوحدة', 'الموقع', 'المورد', 'آخر تعبئة']];
    rows.forEach(item => {
      table.push([item.id, item.name, this._getCategoryLabel(item.category), item.quantity,
        item.available, item.minStock, item.unitPrice, item.location, item.supplier, item.lastRestock]);
    });
    const csv = table.map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `المخزون_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  _byKey(key) {
    return this._rows.find(item => String(item.pk) === String(key)) || null;
  },

  renderTable() {
    const tbody = document.getElementById('inventory-tbody');
    const empty = document.getElementById('inventory-empty');
    const pagination = document.getElementById('inventory-pagination');
    if (!tbody) return;

    const total = Api.ONLINE ? this._count : this._rows.length;
    const start = (this._page - 1) * this._perPage;
    const pageItems = Api.ONLINE ? this._rows : this._rows.slice(start, start + this._perPage);
    const manage = this.canManage();

    if (!total) {
      tbody.innerHTML = '';
      empty?.removeAttribute('hidden');
      if (pagination) pagination.innerHTML = '';
      return;
    }
    empty?.setAttribute('hidden', '');

    tbody.innerHTML = pageItems.map(item => {
      const statusClass = item.stockStatus === 'out' ? 'inactive'
        : item.stockStatus === 'low' ? 'pending' : 'active';
      const statusLabel = item.stockStatus === 'out' ? I18n.t('inventory.outOfStock')
        : item.stockStatus === 'low' ? I18n.t('inventory.lowStock') : I18n.t('inventory.normalStock');
      const actions = `
            <div class="btn-group">
              <button type="button" class="btn btn--ghost btn--sm" data-view="${Utils.escapeHtml(String(item.pk))}">${I18n.t('common.view')}</button>
              ${manage ? `<button type="button" class="btn btn--ghost btn--sm" data-move="${Utils.escapeHtml(String(item.pk))}">${I18n.t('inventory.recordMovement')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-edit="${Utils.escapeHtml(String(item.pk))}">${I18n.t('common.edit')}</button>
              <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete="${Utils.escapeHtml(String(item.pk))}">${I18n.t('common.delete')}</button>` : ''}
            </div>`;
      return `
        <tr>
          <td>
            <div class="table__file-cell">
              <div class="table__file-icon">${this._getCategoryIcon(item.category)}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(item.name)}</div>
                <div class="caption">${Utils.escapeHtml(item.id)}</div>
              </div>
            </div>
          </td>
          <td><span class="table__badge">${Utils.escapeHtml(this._getCategoryLabel(item.category))}</span></td>
          <td>
            <div class="inventory-quantity">
              <span style="${item.stockStatus === 'out' ? 'color: var(--color-danger);' : item.stockStatus === 'low' ? 'color: var(--color-warning);' : ''}">${item.quantity}${item.reserved ? ` <span class="caption">(${item.available})</span>` : ''}</span>
            </div>
          </td>
          <td>${item.minStock}</td>
          <td>${Number(item.unitPrice).toLocaleString()} د.ع</td>
          <td>${Utils.escapeHtml(item.location || '—')}</td>
          <td><span class="table__status table__status--${statusClass}">${statusLabel}</span></td>
          <td class="table__cell--actions">${actions}</td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-view]').forEach(btn => {
      btn.addEventListener('click', () => this.viewItem(this._byKey(btn.getAttribute('data-view'))));
    });
    tbody.querySelectorAll('[data-move]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (!this.canManage()) return this._deny();
        this.openMovementModal(this._byKey(btn.getAttribute('data-move')));
      });
    });
    tbody.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (!this.canManage()) return this._deny();
        this.openItemModal(this._byKey(btn.getAttribute('data-edit')));
      });
    });
    tbody.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (!this.canManage()) return this._deny();
        this.removeItem(this._byKey(btn.getAttribute('data-delete')));
      });
    });

    this.renderPagination(total, pagination);
  },

  async removeItem(item) {
    if (!item) return;
    if (!confirm(I18n.t('inventory.deleteConfirm'))) return;
    if (!Api.ONLINE) {
      InventoryData.delete(item.pk);
      Toast.success(I18n.t('inventory.deleteSuccess'));
      this.refresh();
      return;
    }
    try {
      await Api.del(`/api/inventory-items/${item.pk}/`);
      Toast.success(I18n.t('inventory.deleteSuccess'));
      this.afterSave();
    } catch (error) {
      this._fail(error);
    }
  },

  async viewItem(item) {
    if (!item) return;
    const statusLabel = item.stockStatus === 'out' ? I18n.t('inventory.outOfStock')
      : item.stockStatus === 'low' ? I18n.t('inventory.lowStock') : I18n.t('inventory.normalStock');
    const rows = [
      [I18n.t('inventory.id'), Utils.escapeHtml(item.id)],
      [I18n.t('inventory.category'), Utils.escapeHtml(this._getCategoryLabel(item.category))],
      [I18n.t('inventory.quantity'), `${item.quantity} ${Utils.escapeHtml(item.unit || '')}`],
      [I18n.t('inventory.available'), item.available],
      [I18n.t('inventory.minStock'), item.minStock],
      [I18n.t('inventory.unitPrice'), `${Number(item.unitPrice).toLocaleString()} د.ع`],
      [I18n.t('inventory.location'), Utils.escapeHtml(item.location || '—')],
      [I18n.t('inventory.supplier'), Utils.escapeHtml(item.supplier || '—')],
      [I18n.t('inventory.lastRestock'), Utils.escapeHtml(item.lastRestock || '—')],
      [I18n.t('common.status'), Utils.escapeHtml(statusLabel)],
    ];

    let movements = '';
    if (Api.ONLINE) {
      try {
        const data = await Api.get('/api/stock-movements/', { item: item.pk, page_size: 8 });
        movements = `<div class="detail-row"><span class="detail-label">${I18n.t('inventory.movements')}</span><span class="detail-value">${
          (data.results || []).length
            ? (data.results || []).map(m => `${Utils.escapeHtml(m.moved_on)} — ${
                m.kind === 'in' ? I18n.t('inventory.movementIn') : m.kind === 'out' ? I18n.t('inventory.movementOut') : Utils.escapeHtml(m.kind)
              } ${Number(m.quantity)}${m.reason ? ` (${Utils.escapeHtml(m.reason)})` : ''}`).join('<br>')
            : I18n.t('common.noData')}
        </span></div>`;
      } catch (error) {
        movements = '';
      }
    }

    Modal.open({
      title: item.name,
      content: `<div class="archive-item-detail">${
        rows.map(([label, value]) => `<div class="detail-row"><span class="detail-label">${label}</span><span class="detail-value">${value}</span></div>`).join('')
      }${movements}</div>`,
      actions: [{ label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }]
    });
  },

  openMovementModal(item) {
    if (!item) return;
    Modal.open({
      title: `${I18n.t('inventory.recordMovement')} — ${item.name}`,
      content: `
        <form id="movement-form" novalidate>
          <div class="form-group">
            <label class="form-label">${I18n.t('inventory.currentQuantity')}</label>
            <input type="text" class="form-input" value="${item.quantity}" disabled />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="movement-kind">${I18n.t('inventory.category')}</label>
            <select id="movement-kind" class="form-select">
              <option value="in">${I18n.t('inventory.movementIn')}</option>
              <option value="out">${I18n.t('inventory.movementOut')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="movement-amount">${I18n.t('inventory.restockAmount')}</label>
            <input type="number" id="movement-amount" class="form-input" min="1" value="1" />
          </div>
          <div class="form-group">
            <label class="form-label" for="movement-reason">${I18n.t('inventory.movementReason')}</label>
            <input type="text" id="movement-reason" class="form-input" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('inventory.confirmRestock'), type: 'primary', action: () => this.saveMovement(item) }
      ]
    });
  },

  async saveMovement(item) {
    const kind = document.getElementById('movement-kind').value;
    const quantity = parseInt(document.getElementById('movement-amount').value, 10) || 0;
    const reason = document.getElementById('movement-reason').value.trim();
    if (quantity <= 0) {
      Toast.error(I18n.t('inventory.invalidAmount'));
      return;
    }

    if (!Api.ONLINE) {
      InventoryData.update(item.pk, {
        quantity: kind === 'in' ? item.quantity + quantity : Math.max(0, item.quantity - quantity),
        lastRestock: kind === 'in' ? new Date().toISOString().split('T')[0] : item.lastRestock
      });
      Modal.close();
      Toast.success(I18n.t('inventory.restockSuccess'));
      this.refresh();
      return;
    }

    try {
      await Api.post('/api/stock-movements/', {
        item: item.pk, kind, quantity, reason, moved_on: new Date().toISOString().split('T')[0]
      });
      Modal.close();
      Toast.success(I18n.t('inventory.movementSaved'));
      this.afterSave();
    } catch (error) {
      Toast.error(this._fieldError(error) || error?.message || I18n.t('common.requestFailed'));
    }
  },

  renderPagination(total, el) {
    if (!el) return;
    if (typeof ListHelper !== 'undefined') {
      const state = Api.ONLINE
        ? { page: this._page, pages: Math.max(1, Math.ceil(total / this._perPage)), total,
            start: (this._page - 1) * this._perPage, end: Math.min((this._page - 1) * this._perPage + this._perPage, total) }
        : ListHelper.paginate(this._rows, this._page, this._perPage);
      this._page = state.page;
      ListHelper.renderPagination(el, state, p => {
        if (Api.ONLINE) { this._page = p; this.load(); }
        else { this._page = p; this.renderTable(); }
      });
      return;
    }

    const pages = Math.ceil(total / this._perPage) || 1;
    const from = total ? (this._page - 1) * this._perPage + 1 : 0;
    const to = Math.min(this._page * this._perPage, total);
    let buttons = '';
    for (let i = 1; i <= pages; i++) {
      buttons += `<button class="pagination__btn ${i === this._page ? 'pagination__btn--active' : ''}" data-page="${i}">${i}</button>`;
    }
    el.innerHTML = `<div class="pagination">
      <div class="pagination__info">${I18n.t('common.showing')} ${from}–${to} ${I18n.t('common.of')} ${total}</div>
      <div class="pagination__nav">${buttons}</div></div>`;
    el.querySelectorAll('[data-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        this._page = Number(btn.getAttribute('data-page'));
        if (Api.ONLINE) this.load(); else this.renderTable();
      });
    });
  }
};
