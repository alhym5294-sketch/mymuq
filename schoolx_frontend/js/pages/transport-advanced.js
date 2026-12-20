/* صفحة النقل المتقدمة */

const TransportAdvancedPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadRoutes();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-add-route')?.addEventListener('click', () => this.showAddRouteModal());
    document.getElementById('btn-add-bus')?.addEventListener('click', () => this.showAddBusModal());
    document.getElementById('btn-add-driver')?.addEventListener('click', () => this.showAddDriverModal());
    document.getElementById('btn-gps-map')?.addEventListener('click', () => this.showGpsMap());

    document.getElementById('route-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadRoutes(e.target.value);
    });

    document.getElementById('filter-route-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadRoutes();
    });
  },

  initTabs() {
    const tabs = document.querySelectorAll('.tab__button');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.tab__button').forEach(t => t.classList.remove('tab__button--active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('tab-content--active'));

        tab.classList.add('tab__button--active');
        const tabId = tab.dataset.tab;
        document.getElementById(tabId)?.classList.add('tab-content--active');

        if (tabId === 'buses') {
          this.loadBuses();
        } else if (tabId === 'drivers') {
          this.loadDrivers();
        } else if (tabId === 'tracking') {
          this.loadTracking();
        } else if (tabId === 'alerts') {
          this.loadAlerts();
        }
      });
    });
  },

  loadStats() {
    const stats = TransportAdvancedData.getStats();
    document.getElementById('stat-routes').textContent = stats.routes;
    document.getElementById('stat-active').textContent = stats.active;
    document.getElementById('stat-students').textContent = stats.students;
    document.getElementById('stat-onroute').textContent = stats.onroute;
  },

  loadRoutes(search = '') {
    let routes = TransportAdvancedData.getRoutes();

    const statusFilter = document.getElementById('filter-route-status')?.value;

    if (statusFilter) {
      routes = routes.filter(r => r.status === statusFilter);
    }
    if (search) {
      routes = routes.filter(r =>
        r.name.toLowerCase().includes(search.toLowerCase()) ||
        r.driverName.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderRoutes(routes);
  },

  renderRoutes(routes) {
    const tbody = document.getElementById('routes-tbody');
    const emptyState = document.getElementById('routes-empty');

    if (routes.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = routes.map(route => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(route.name)}</div>
        </td>
        <td>${Utils.escapeHtml(route.busNumber)}</td>
        <td>${Utils.escapeHtml(route.driverName)}</td>
        <td>${route.students} / ${route.capacity}</td>
        <td>${route.stops.length} ${I18n.t('transport.stops')}</td>
        <td><span class="badge badge--${route.status === 'active' ? 'success' : 'secondary'}">${Utils.escapeHtml(this.getRouteStatusLabel(route.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.viewRoute(${route.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.editRoute(${route.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadBuses() {
    const buses = TransportAdvancedData.getBuses();
    const tbody = document.getElementById('buses-tbody');
    const emptyState = document.getElementById('buses-empty');

    if (buses.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = buses.map(bus => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(bus.busNumber)}</div>
        </td>
        <td>${Utils.escapeHtml(bus.plateNumber)}</td>
        <td>${bus.capacity}</td>
        <td>${Utils.escapeHtml(bus.model)} (${Utils.escapeHtml(bus.year)})</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getBusStatusBadgeClass(bus.status))}">${Utils.escapeHtml(this.getBusStatusLabel(bus.status))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(bus.lastMaintenance))}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.viewBus(${bus.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.editBus(${bus.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadDrivers() {
    const drivers = TransportAdvancedData.getDrivers();
    const tbody = document.getElementById('drivers-tbody');
    const emptyState = document.getElementById('drivers-empty');

    if (drivers.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = drivers.map(driver => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(driver.name)}</div>
        </td>
        <td>${Utils.escapeHtml(driver.phone)}</td>
        <td>${Utils.escapeHtml(driver.license)}</td>
        <td>${Utils.escapeHtml(driver.assignedBus || 'غير معين')}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getDriverStatusBadgeClass(driver.status))}">${Utils.escapeHtml(this.getDriverStatusLabel(driver.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.viewDriver(${driver.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.editDriver(${driver.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadTracking() {
    const activeBuses = TransportAdvancedData.getBusesOnRoute();
    const container = document.getElementById('tracking-buses');

    container.innerHTML = activeBuses.map(bus => `
      <div class="tracking-bus-card">
        <div class="tracking-bus-card__header">
          <span class="tracking-bus-card__number">${Utils.escapeHtml(bus.busNumber)}</span>
          <span class="badge badge--success">${I18n.t('transport.onRoute')}</span>
        </div>
        <div class="tracking-bus-card__location">
          <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
          ${Utils.escapeHtml(bus.currentLocation)}
        </div>
        <div class="tracking-bus-card__meta">
          <div>السائق: ${Utils.escapeHtml(bus.driverName)}</div>
          <div>الطلاب: ${bus.students}</div>
        </div>
      </div>
    `).join('');
  },

  loadAlerts() {
    const alerts = TransportAdvancedData.getAlerts();
    const tbody = document.getElementById('alerts-tbody');
    const emptyState = document.getElementById('alerts-empty');

    if (alerts.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = alerts.map(alert => `
      <tr>
        <td>${Utils.escapeHtml(alert.busNumber)}</td>
        <td><span class="badge badge--${alert.type === 'arrival' ? 'success' : 'info'}">${Utils.escapeHtml(this.getAlertTypeLabel(alert.type))}</span></td>
        <td>${Utils.escapeHtml(alert.stop)}</td>
        <td>${Utils.escapeHtml(alert.time)}</td>
        <td><span class="badge badge--${alert.status === 'sent' ? 'success' : 'warning'}">${Utils.escapeHtml(this.getAlertStatusLabel(alert.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="TransportAdvancedPage.resendAlert(${alert.id})" title="${I18n.t('common.resend')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  showAddRouteModal() {
    Toast.show('ميزة إضافة الخط قريباً', 'info');
  },

  showAddBusModal() {
    Toast.show('ميزة إضافة الباص قريباً', 'info');
  },

  showAddDriverModal() {
    Toast.show('ميزة إضافة السائق قريباً', 'info');
  },

  showGpsMap() {
    Toast.show('ميزة خريطة تتبع GPS قريباً', 'info');
  },

  viewRoute(id) {
    const route = TransportAdvancedData.getRoutes().find(r => r.id === id);
    if (!route) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(route.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.bus')}:</span>
          <span class="detail-value">${Utils.escapeHtml(route.busNumber)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.driver')}:</span>
          <span class="detail-value">${Utils.escapeHtml(route.driverName)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.students')}:</span>
          <span class="detail-value">${route.students} / ${route.capacity}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الموقع الحالي:</span>
          <span class="detail-value">${Utils.escapeHtml(route.currentLocation)}</span>
        </div>
        <div style="margin-top: 1rem;">
          <h4 style="margin-bottom: 0.5rem;">${I18n.t('transport.stops')}</h4>
          ${route.stops.map((stop, i) => `
            <div style="padding: 0.5rem; background: var(--color-bg-subtle); border-radius: var(--border-radius); margin-bottom: 0.25rem;">
              ${i + 1}. ${Utils.escapeHtml(stop)}
            </div>
          `).join('')}
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewBus(id) {
    const bus = TransportAdvancedData.getBuses().find(b => b.id === id);
    if (!bus) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(bus.busNumber)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.plate')}:</span>
          <span class="detail-value">${Utils.escapeHtml(bus.plateNumber)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.model')}:</span>
          <span class="detail-value">${Utils.escapeHtml(bus.model)} (${Utils.escapeHtml(bus.year)})</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.capacity')}:</span>
          <span class="detail-value">${bus.capacity}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.status')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getBusStatusLabel(bus.status))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">GPS:</span>
          <span class="detail-value">${bus.gpsEnabled ? 'مفعّل' : 'غير مفعّل'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">نوع الوقود:</span>
          <span class="detail-value">${Utils.escapeHtml(bus.fuelType)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.lastMaintenance')}:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(bus.lastMaintenance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الصيانة القادمة:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(bus.nextMaintenance))}</span>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewDriver(id) {
    const driver = TransportAdvancedData.getDrivers().find(d => d.id === id);
    if (!driver) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(driver.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.phone')}:</span>
          <span class="detail-value">${Utils.escapeHtml(driver.phone)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.license')}:</span>
          <span class="detail-value">${Utils.escapeHtml(driver.license)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">انتهاء الرخصة:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(driver.licenseExpiry))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.assignedBus')}:</span>
          <span class="detail-value">${Utils.escapeHtml(driver.assignedBus || 'غير معين')}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('transport.status')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getDriverStatusLabel(driver.status))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الخبرة:</span>
          <span class="detail-value">${driver.experience} سنوات</span>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  editRoute(id) {
    Toast.show('ميزة تعديل الخط قريباً', 'info');
  },

  editBus(id) {
    Toast.show('ميزة تعديل الباص قريباً', 'info');
  },

  editDriver(id) {
    Toast.show('ميزة تعديل السائق قريباً', 'info');
  },

  resendAlert(id) {
    Toast.show('تمت إعادة إرسال التنبيه بنجاح', 'success');
  },

  getRouteStatusLabel(status) {
    const labels = {
      active: 'نشط',
      inactive: 'غير نشط',
      on_route: 'على الطريق',
      delayed: 'متأخر',
      breakdown: 'عطل'
    };
    return labels[status] || status;
  },

  getBusStatusLabel(status) {
    const labels = {
      active: 'نشط',
      maintenance: 'تحت الصيانة',
      inactive: 'غير نشط'
    };
    return labels[status] || status;
  },

  getDriverStatusLabel(status) {
    const labels = {
      active: 'نشط',
      'on-leave': 'في إجازة',
      inactive: 'غير نشط'
    };
    return labels[status] || status;
  },

  getAlertTypeLabel(type) {
    const labels = {
      arrival: 'وصول',
      departure: 'مغادرة'
    };
    return labels[type] || type;
  },

  getAlertStatusLabel(status) {
    const labels = {
      sent: 'تم الإرسال',
      pending: 'قيد الانتظار'
    };
    return labels[status] || status;
  },

  getBusStatusBadgeClass(status) {
    const classes = {
      active: 'success',
      maintenance: 'warning',
      inactive: 'secondary'
    };
    return classes[status] || 'secondary';
  },

  getDriverStatusBadgeClass(status) {
    const classes = {
      active: 'success',
      'on-leave': 'warning',
      inactive: 'secondary'
    };
    return classes[status] || 'secondary';
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    TransportAdvancedPage.init();
    I18n.apply();
  }
});
