/* نظام إدارة المخزون */
const InventoryManagement = {
  items: [],
  movements: [],
  suppliers: [],
  alerts: [],

  init() {
    this.loadItems();
    this.loadMovements();
    this.loadSuppliers();
    this.loadAlerts();
    this.bindEvents();
    this.renderStats();
    this.renderItems();
    this.renderMovements();
    this.renderSuppliers();
    this.renderAlerts();
    this.initTabs();
  },

  initTabs() {
    const tabs = document.querySelectorAll('.tab__button');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        const tabId = tab.dataset.tab;
        document.querySelectorAll('.tab__button').forEach(t => t.classList.remove('tab__button--active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('tab-content--active'));
        tab.classList.add('tab__button--active');
        document.getElementById(tabId)?.classList.add('tab-content--active');
      });
    });
  },

  loadItems() {
    const stored = localStorage.getItem('inventory_items');
    this.items = stored ? JSON.parse(stored) : this.getDefaultItems();
  },

  getDefaultItems() {
    return [
      { id: 'inv_1', code: 'INV-001', name: 'دفتر 100 ورقة', category: 'stationery', unit: 'piece', currentStock: 500, minStock: 100, maxStock: 1000, price: 2.5 },
      { id: 'inv_2', code: 'INV-002', name: 'قلم حبر', category: 'stationery', unit: 'piece', currentStock: 300, minStock: 50, maxStock: 500, price: 0.5 },
      { id: 'inv_3', code: 'INV-003', name: 'حاسوب محمول', category: 'electronics', unit: 'piece', currentStock: 20, minStock: 5, maxStock: 50, price: 1500 }
    ];
  },

  loadMovements() {
    const stored = localStorage.getItem('inventory_movements');
    this.movements = stored ? JSON.parse(stored) : [];
  },

  loadSuppliers() {
    const stored = localStorage.getItem('inventory_suppliers');
    this.suppliers = stored ? JSON.parse(stored) : this.getDefaultSuppliers();
  },

  getDefaultSuppliers() {
    return [
      { id: 'sup_1', name: 'شركة المستلزمات المدرسية', contact: 'محمد علي', phone: '0771234567', rating: 4.5 },
      { id: 'sup_2', name: 'مورد الأجهزة', contact: 'فاطمة حسن', phone: '0779876543', rating: 4.0 }
    ];
  },

  loadAlerts() {
    const stored = localStorage.getItem('inventory_alerts');
    this.alerts = stored ? JSON.parse(stored) : [];
  },

  checkLowStock() {
    this.alerts = this.items.filter(item => item.currentStock <= item.minStock).map(item => ({
      id: 'alert_' + item.id,
      itemId: item.id,
      itemName: item.name,
      type: 'low-stock',
      message: `المخزون منخفض: ${item.name} (${item.currentStock} قطعة)`,
      date: new Date().toISOString().split('T')[0]
    }));
    localStorage.setItem('inventory_alerts', JSON.stringify(this.alerts));
  },

  bindEvents() {
    document.getElementById('btn-add-item')?.addEventListener('click', () => this.showAddItemModal());
    document.getElementById('btn-add-movement')?.addEventListener('click', () => this.showAddMovementModal());
    document.getElementById('btn-add-supplier')?.addEventListener('click', () => this.showAddSupplierModal());
    document.getElementById('item-search')?.addEventListener('input', (e) => this.renderItems(e.target.value));
  },

  renderStats() {
    const totalItems = this.items.length;
    const lowStock = this.items.filter(i => i.currentStock <= i.minStock).length;
    const totalValue = this.items.reduce((sum, item) => sum + (item.currentStock * item.price), 0);

    document.getElementById('stat-total-items').textContent = totalItems;
    document.getElementById('stat-low-stock').textContent = lowStock;
    document.getElementById('stat-total-value').textContent = totalValue.toLocaleString() + ' د.ع';
  },

  renderItems(searchQuery = '') {
    const tbody = document.getElementById('items-tbody');
    const emptyState = document.getElementById('items-empty');

    let items = [...this.items];

    if (searchQuery) {
      items = items.filter(i => i.name.includes(searchQuery) || i.code.includes(searchQuery));
    }

    if (items.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = items.map(item => `
      <tr>
        <td>${Utils.escapeHtml(item.code)}</td>
        <td>${Utils.escapeHtml(item.name)}</td>
        <td>${Utils.escapeHtml(this.getCategoryLabel(item.category))}</td>
        <td>${item.currentStock} ${Utils.escapeHtml(item.unit)}</td>
        <td>${item.minStock}</td>
        <td>${item.maxStock}</td>
        <td>${item.price.toLocaleString()} د.ع</td>
        <td>
          <span class="badge badge--${item.currentStock <= item.minStock ? 'danger' : 'success'}">
            ${item.currentStock <= item.minStock ? 'منخفض' : 'طبيعي'}
          </span>
        </td>
        <td>
          <button class="btn btn--link btn--sm" onclick="InventoryManagement.editItem(${Utils.jsArg(item.id)})">تعديل</button>
          <button class="btn btn--link btn--sm" onclick="InventoryManagement.deleteItem(${Utils.jsArg(item.id)})">حذف</button>
        </td>
      </tr>
    `).join('');
  },

  renderMovements() {
    const tbody = document.getElementById('movements-tbody');
    if (!tbody) return;

    tbody.innerHTML = this.movements.slice(-10).reverse().map(m => `
      <tr>
        <td>${Utils.escapeHtml(m.date)}</td>
        <td>${Utils.escapeHtml(this.getItemName(m.itemId))}</td>
        <td>
          <span class="badge badge--${m.type === 'inbound' ? 'success' : 'danger'}">
            ${m.type === 'inbound' ? 'وارد' : 'صادر'}
          </span>
        </td>
        <td>${m.quantity}</td>
        <td>${Utils.escapeHtml(m.description)}</td>
      </tr>
    `).join('');
  },

  renderSuppliers() {
    const tbody = document.getElementById('suppliers-tbody');
    if (!tbody) return;

    tbody.innerHTML = this.suppliers.map(s => `
      <tr>
        <td>${Utils.escapeHtml(s.name)}</td>
        <td>${Utils.escapeHtml(s.contact)}</td>
        <td>${Utils.escapeHtml(s.phone)}</td>
        <td>${s.rating}/5</td>
        <td>
          <button class="btn btn--link btn--sm" onclick="InventoryManagement.editSupplier(${Utils.jsArg(s.id)})">تعديل</button>
          <button class="btn btn--link btn--sm" onclick="InventoryManagement.deleteSupplier(${Utils.jsArg(s.id)})">حذف</button>
        </td>
      </tr>
    `).join('');
  },

  renderAlerts() {
    const tbody = document.getElementById('alerts-tbody');
    if (!tbody) return;

    this.checkLowStock();

    if (this.alerts.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">لا توجد تنبيهات</td></tr>';
      return;
    }

    tbody.innerHTML = this.alerts.map(a => `
      <tr>
        <td>${Utils.escapeHtml(a.itemName)}</td>
        <td>${Utils.escapeHtml(a.message)}</td>
        <td>${Utils.escapeHtml(a.date)}</td>
        <td>
          <button class="btn btn--primary btn--sm" onclick="InventoryManagement.createOrder(${Utils.jsArg(a.itemId)})">طلب</button>
        </td>
      </tr>
    `).join('');
  },

  getCategoryLabel(category) {
    const labels = { stationery: 'مستلزمات دراسية', electronics: 'أجهزة', furniture: 'أثاث', cleaning: 'مواد نظافة', food: 'طعام' };
    return labels[category] || category;
  },

  getItemName(id) {
    const item = this.items.find(i => i.id === id);
    return item ? item.name : id;
  },

  showAddItemModal() {
    Toast.show('إضافة مادة قيد التطوير', 'info');
  },

  showAddMovementModal() {
    Toast.show('إضافة حركة قيد التطوير', 'info');
  },

  showAddSupplierModal() {
    Toast.show('إضافة مورد قيد التطوير', 'info');
  },

  editItem(id) {
    Toast.show('تعديل المادة قيد التطوير', 'info');
  },

  deleteItem(id) {
    if (!confirm('هل أنت متأكد من حذف هذه المادة؟')) return;
    this.items = this.items.filter(i => i.id !== id);
    localStorage.setItem('inventory_items', JSON.stringify(this.items));
    this.renderStats();
    this.renderItems();
    Toast.show('تم حذف المادة', 'success');
  },

  editSupplier(id) {
    Toast.show('تعديل المورد قيد التطوير', 'info');
  },

  deleteSupplier(id) {
    if (!confirm('هل أنت متأكد من حذف هذا المورد؟')) return;
    this.suppliers = this.suppliers.filter(s => s.id !== id);
    localStorage.setItem('inventory_suppliers', JSON.stringify(this.suppliers));
    this.renderSuppliers();
    Toast.show('تم حذف المورد', 'success');
  },

  createOrder(itemId) {
    const item = this.items.find(i => i.id === itemId);
    if (!item) return;
    const order = {
      id: 'order_' + Date.now(),
      itemId: item.id,
      itemName: item.name,
      quantity: item.maxStock - item.currentStock,
      supplierId: this.suppliers[0]?.id || '',
      status: 'pending',
      date: new Date().toISOString().split('T')[0]
    };
    const orders = JSON.parse(localStorage.getItem('inventory_orders') || '[]');
    orders.push(order);
    localStorage.setItem('inventory_orders', JSON.stringify(orders));
    Toast.show(`تم إنشاء طلب شراء لـ ${item.name}`, 'success');
  },

  saveItems() {
    localStorage.setItem('inventory_items', JSON.stringify(this.items));
  },

  saveMovements() {
    localStorage.setItem('inventory_movements', JSON.stringify(this.movements));
  },

  saveSuppliers() {
    localStorage.setItem('inventory_suppliers', JSON.stringify(this.suppliers));
  },

  saveAlerts() {
    localStorage.setItem('inventory_alerts', JSON.stringify(this.alerts));
  }
};
