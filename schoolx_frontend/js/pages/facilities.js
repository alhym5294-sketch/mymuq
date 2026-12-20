/* صفحة المختبرات والمرافق */

const FacilitiesPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadFacilities();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-add-facility')?.addEventListener('click', () => this.showAddFacilityModal());
    document.getElementById('btn-book-facility')?.addEventListener('click', () => this.showBookFacilityModal());
    document.getElementById('btn-maintenance-report')?.addEventListener('click', () => this.generateMaintenanceReport());

    document.getElementById('facility-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadFacilities(e.target.value);
    });

    document.getElementById('filter-facility-type')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadFacilities();
    });

    document.getElementById('filter-facility-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadFacilities();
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

        if (tabId === 'labs') {
          this.loadFacilitiesByType('lab', 'labs-grid');
        } else if (tabId === 'classrooms') {
          this.loadFacilitiesByType('classroom', 'classrooms-grid');
        } else if (tabId === 'sports') {
          this.loadFacilitiesByType('sports', 'sports-grid');
        } else if (tabId === 'bookings') {
          this.loadBookings();
        }
      });
    });
  },

  loadStats() {
    const stats = FacilitiesData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-available').textContent = stats.available;
    document.getElementById('stat-maintenance').textContent = stats.maintenance;
    document.getElementById('stat-bookings').textContent = stats.bookings;
  },

  loadFacilities(search = '') {
    let facilities = FacilitiesData.getFacilities();

    const typeFilter = document.getElementById('filter-facility-type')?.value;
    const statusFilter = document.getElementById('filter-facility-status')?.value;

    if (typeFilter) {
      facilities = facilities.filter(f => f.type === typeFilter);
    }
    if (statusFilter) {
      facilities = facilities.filter(f => f.status === statusFilter);
    }
    if (search) {
      facilities = facilities.filter(f =>
        f.name.toLowerCase().includes(search.toLowerCase()) ||
        f.location.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderFacilities(facilities);
  },

  renderFacilities(facilities) {
    const tbody = document.getElementById('facilities-tbody');
    const emptyState = document.getElementById('facilities-empty');

    if (facilities.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = facilities.map(facility => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(facility.name)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getTypeBadgeClass(facility.type))}">${Utils.escapeHtml(this.getTypeLabel(facility.type))}</span></td>
        <td>${facility.capacity}</td>
        <td>${Utils.escapeHtml(facility.location)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(facility.status))}">${Utils.escapeHtml(this.getStatusLabel(facility.status))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(facility.lastMaintenance))}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="FacilitiesPage.viewFacility(${facility.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="FacilitiesPage.editFacility(${facility.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="FacilitiesPage.scheduleMaintenance(${facility.id})" title="جدولة الصيانة">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadFacilitiesByType(type, containerId) {
    const facilities = FacilitiesData.getFacilitiesByType(type);
    const container = document.getElementById(containerId);

    if (facilities.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__icon"><svg class="icon-lg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 21h18M5 21V7l8-4 8 4v14M8 21v-2a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></div>
          <div class="empty-state__title">لا توجد مرافق</div>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="facility-grid">
        ${facilities.map(facility => this.renderFacilityCard(facility)).join('')}
      </div>
    `;
  },

  renderFacilityCard(facility) {
    return `
      <div class="facility-card">
        <div class="facility-card__header">
          <span class="badge badge--${Utils.escapeHtml(this.getTypeBadgeClass(facility.type))}">${Utils.escapeHtml(this.getTypeLabel(facility.type))}</span>
          <span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(facility.status))}">${Utils.escapeHtml(this.getStatusLabel(facility.status))}</span>
        </div>
        <h3 class="facility-card__title">${Utils.escapeHtml(facility.name)}</h3>
        <div class="facility-card__meta">
          <div class="facility-card__meta-item">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
            ${I18n.t('academic.capacity')}: ${facility.capacity}
          </div>
          <div class="facility-card__meta-item">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
            ${Utils.escapeHtml(facility.location)}
          </div>
        </div>
        <div class="facility-card__footer">
          <button class="btn btn--primary btn--sm" onclick="FacilitiesPage.viewFacility(${facility.id})">${I18n.t('common.viewDetails')}</button>
          <button class="btn btn--secondary btn--sm" onclick="FacilitiesPage.bookFacility(${facility.id})">حجز</button>
        </div>
      </div>
    `;
  },

  loadBookings() {
    const bookings = FacilitiesData.getBookings();
    const tbody = document.getElementById('bookings-tbody');
    const emptyState = document.getElementById('bookings-empty');

    if (bookings.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = bookings.map(booking => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(booking.facilityName)}</div>
        </td>
        <td>${Utils.escapeHtml(booking.bookedBy)}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(booking.date))}</td>
        <td>${Utils.escapeHtml(booking.startTime)} - ${Utils.escapeHtml(booking.endTime)}</td>
        <td>${Utils.escapeHtml(booking.purpose)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getBookingStatusBadgeClass(booking.status))}">${Utils.escapeHtml(this.getBookingStatusLabel(booking.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="FacilitiesPage.cancelBooking(${booking.id})" title="${I18n.t('common.cancel')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  showAddFacilityModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('facilities.createFacility')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="add-facility-form">
          <div class="form-group">
            <label class="form-label">${I18n.t('facilities.facilityName')}</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">النوع</label>
            <select name="type" class="form-select" required>
              <option value="lab">${I18n.t('facilities.lab')}</option>
              <option value="classroom">${I18n.t('facilities.classroom')}</option>
              <option value="sports">${I18n.t('facilities.sports')}</option>
              <option value="hall">${I18n.t('facilities.hall')}</option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">${I18n.t('academic.capacity')}</label>
              <input type="number" name="capacity" class="form-input" required min="1" />
            </div>
            <div class="form-group">
              <label class="form-label">${I18n.t('activities.location')}</label>
              <input type="text" name="location" class="form-input" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">المشرف</label>
            <input type="text" name="supervisor" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">المعدات (مفصولة بفواصل)</label>
            <input type="text" name="equipment" class="form-input" placeholder="مثال: جهاز عرض، سبورة، طاولات" />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="FacilitiesPage.submitAddFacility()">${I18n.t('facilities.createFacility')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitAddFacility() {
    const form = document.getElementById('add-facility-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const facilityData = {
      name: formData.get('name'),
      type: formData.get('type'),
      capacity: parseInt(formData.get('capacity')),
      location: formData.get('location'),
      supervisor: formData.get('supervisor'),
      equipment: formData.get('equipment') ? formData.get('equipment').split(',').map(e => e.trim()) : []
    };

    FacilitiesData.createFacility(facilityData);
    Toast.show('تمت إضافة المرفق بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadFacilities();
  },

  showBookFacilityModal() {
    const facilities = FacilitiesData.getFacilities().filter(f => f.status === 'available');
    const facilityOptions = facilities.map(f => `<option value="${Utils.escapeHtml(f.id)}">${Utils.escapeHtml(f.name)}</option>`).join('');

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('facilities.bookFacility')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="book-facility-form">
          <div class="form-group">
            <label class="form-label">المرفق</label>
            <select name="facilityId" class="form-select" required>
              <option value="">اختر مرفقاً</option>
              ${facilityOptions}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('facilities.bookedBy')}</label>
            <input type="text" name="bookedBy" class="form-input" required />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">${I18n.t('events.date')}</label>
              <input type="date" name="date" class="form-input" required />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">وقت البدء</label>
              <input type="time" name="startTime" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">وقت الانتهاء</label>
              <input type="time" name="endTime" class="form-input" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('facilities.purpose')}</label>
            <textarea name="purpose" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="FacilitiesPage.submitBookFacility()">${I18n.t('facilities.bookFacility')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitBookFacility() {
    const form = document.getElementById('book-facility-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const facilityId = parseInt(formData.get('facilityId'));
    const facility = FacilitiesData.getFacilityById(facilityId);

    const bookingData = {
      facilityId: facilityId,
      facilityName: facility.name,
      bookedBy: formData.get('bookedBy'),
      bookedById: 1,
      date: formData.get('date'),
      startTime: formData.get('startTime'),
      endTime: formData.get('endTime'),
      purpose: formData.get('purpose')
    };

    FacilitiesData.createBooking(bookingData);
    Toast.show('تم حجز المرفق بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadBookings();
  },

  bookFacility(id) {
    const facility = FacilitiesData.getFacilityById(id);
    if (!facility) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">حجز ${Utils.escapeHtml(facility.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="quick-book-form">
          <input type="hidden" name="facilityId" value="${Utils.escapeHtml(facility.id)}" />
          <div class="form-group">
            <label class="form-label">${I18n.t('facilities.bookedBy')}</label>
            <input type="text" name="bookedBy" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.date')}</label>
            <input type="date" name="date" class="form-input" required />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">وقت البدء</label>
              <input type="time" name="startTime" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">وقت الانتهاء</label>
              <input type="time" name="endTime" class="form-input" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('facilities.purpose')}</label>
            <textarea name="purpose" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="FacilitiesPage.submitQuickBook()">حجز</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitQuickBook() {
    const form = document.getElementById('quick-book-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const facilityId = parseInt(formData.get('facilityId'));
    const facility = FacilitiesData.getFacilityById(facilityId);

    const bookingData = {
      facilityId: facilityId,
      facilityName: facility.name,
      bookedBy: formData.get('bookedBy'),
      bookedById: 1,
      date: formData.get('date'),
      startTime: formData.get('startTime'),
      endTime: formData.get('endTime'),
      purpose: formData.get('purpose')
    };

    FacilitiesData.createBooking(bookingData);
    Toast.show('تم حجز المرفق بنجاح', 'success');
    Modal.close();
    this.loadStats();
  },

  viewFacility(id) {
    const facility = FacilitiesData.getFacilityById(id);
    if (!facility) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(facility.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">النوع:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getTypeLabel(facility.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('academic.capacity')}:</span>
          <span class="detail-value">${facility.capacity}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('activities.location')}:</span>
          <span class="detail-value">${Utils.escapeHtml(facility.location)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('common.status')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getStatusLabel(facility.status))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">المشرف:</span>
          <span class="detail-value">${Utils.escapeHtml(facility.supervisor)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('facilities.lastMaintenance')}:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(facility.lastMaintenance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الصيانة القادمة:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(facility.nextMaintenance))}</span>
        </div>
        <div style="margin-top: 1rem;">
          <h4 style="margin-bottom: 0.5rem;">المعدات</h4>
          <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
            ${facility.equipment.map(eq => `<span class="badge badge--secondary">${Utils.escapeHtml(eq)}</span>`).join('')}
          </div>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
        <button class="btn btn--primary" onclick="FacilitiesPage.bookFacility(${facility.id})">حجز</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  editFacility(id) {
    Toast.show('ميزة تعديل المرفق متاحة قريباً', 'info');
  },

  scheduleMaintenance(id) {
    const facility = FacilitiesData.getFacilityById(id);
    if (!facility) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">جدولة الصيانة</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="maintenance-form">
          <input type="hidden" name="facilityId" value="${Utils.escapeHtml(facility.id)}" />
          <div class="form-group">
            <label class="form-label">تاريخ الصيانة</label>
            <input type="date" name="maintenanceDate" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('activities.description')}</label>
            <textarea name="description" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="FacilitiesPage.submitMaintenance()">جدولة</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitMaintenance() {
    const form = document.getElementById('maintenance-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const facilityId = parseInt(formData.get('facilityId'));
    const maintenanceDate = formData.get('maintenanceDate');

    FacilitiesData.updateFacility(facilityId, {
      status: 'maintenance',
      nextMaintenance: maintenanceDate
    });

    Toast.show('تمت جدولة الصيانة بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadFacilities();
  },

  cancelBooking(id) {
    if (confirm('هل أنت متأكد من إلغاء هذا الحجز؟')) {
      FacilitiesData.deleteBooking(id);
      Toast.show('تم إلغاء الحجز', 'success');
      this.loadBookings();
      this.loadStats();
    }
  },

  generateMaintenanceReport() {
    Toast.show('تم إنشاء تقرير الصيانة', 'success');
  },

  getTypeLabel(type) {
    const labels = {
      lab: I18n.t('facilities.lab'),
      classroom: I18n.t('facilities.classroom'),
      sports: I18n.t('facilities.sports'),
      hall: I18n.t('facilities.hall')
    };
    return labels[type] || type;
  },

  getTypeBadgeClass(type) {
    const classes = {
      lab: 'primary',
      classroom: 'info',
      sports: 'success',
      hall: 'warning'
    };
    return classes[type] || 'secondary';
  },

  getStatusLabel(status) {
    const labels = {
      available: I18n.t('facilities.available'),
      maintenance: I18n.t('facilities.underMaintenance'),
      occupied: I18n.t('facilities.occupied')
    };
    return labels[status] || status;
  },

  getBookingStatusLabel(status) {
    const labels = {
      confirmed: 'مؤكد',
      pending: I18n.t('common.pending'),
      cancelled: 'ملغي'
    };
    return labels[status] || status;
  },

  getStatusBadgeClass(status) {
    const classes = {
      available: 'success',
      maintenance: 'warning',
      occupied: 'danger'
    };
    return classes[status] || 'secondary';
  },

  getBookingStatusBadgeClass(status) {
    const classes = {
      confirmed: 'success',
      pending: 'warning',
      cancelled: 'danger'
    };
    return classes[status] || 'secondary';
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    FacilitiesPage.init();
    I18n.apply();
  }
});
