/* صفحة الفعاليات والأنشطة */

const EventsPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadEvents();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-create-event')?.addEventListener('click', () => this.showCreateEventModal());
    document.getElementById('btn-create-activity')?.addEventListener('click', () => this.showCreateActivityModal());
    document.getElementById('btn-calendar-view')?.addEventListener('click', () => this.showCalendarView());

    document.getElementById('event-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadEvents(e.target.value);
    });

    document.getElementById('filter-event-type')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadEvents();
    });

    document.getElementById('filter-event-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadEvents();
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

        if (tabId === 'upcoming') {
          this.loadUpcomingEvents();
        } else if (tabId === 'past') {
          this.loadPastEvents();
        } else if (tabId === 'activities') {
          this.loadActivities();
        }
      });
    });
  },

  loadStats() {
    const stats = EventsData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-upcoming').textContent = stats.upcoming;
    document.getElementById('stat-registered').textContent = stats.registered;
    document.getElementById('stat-month').textContent = stats.month;
  },

  loadEvents(search = '') {
    let events = EventsData.getEvents();

    const typeFilter = document.getElementById('filter-event-type')?.value;
    const statusFilter = document.getElementById('filter-event-status')?.value;

    if (typeFilter) {
      events = events.filter(e => e.type === typeFilter);
    }
    if (statusFilter) {
      events = events.filter(e => e.status === statusFilter);
    }
    if (search) {
      events = events.filter(e =>
        e.name.toLowerCase().includes(search.toLowerCase()) ||
        e.location.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderEvents(events);
  },

  renderEvents(events) {
    const tbody = document.getElementById('events-tbody');
    const emptyState = document.getElementById('events-empty');

    if (events.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = events.map(event => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(event.name)}</div>
        </td>
        <td><span class="badge badge--${this.getTypeBadgeClass(event.type)}">${Utils.escapeHtml(this.getTypeLabel(event.type))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(event.date))}</td>
        <td>${Utils.escapeHtml(event.location)}</td>
        <td>${event.registered} / ${event.capacity}</td>
        <td><span class="badge badge--${this.getStatusBadgeClass(event.status)}">${Utils.escapeHtml(this.getStatusLabel(event.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="EventsPage.viewEvent(${event.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="EventsPage.editEvent(${event.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="EventsPage.deleteEvent(${event.id})" title="${I18n.t('common.delete')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadUpcomingEvents() {
    const events = EventsData.getUpcomingEvents();
    const container = document.getElementById('upcoming-grid');

    if (events.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__icon"><svg class="icon-lg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></div>
          <div class="empty-state__title">لا توجد فعاليات قادمة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="event-grid">
        ${events.map(event => this.renderEventCard(event)).join('')}
      </div>
    `;
  },

  loadPastEvents() {
    const events = EventsData.getPastEvents();
    const container = document.getElementById('past-grid');

    if (events.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__icon"><svg class="icon-lg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></div>
          <div class="empty-state__title">لا توجد فعاليات سابقة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="event-grid">
        ${events.map(event => this.renderEventCard(event)).join('')}
      </div>
    `;
  },

  renderEventCard(event) {
    const registrationPercent = event.capacity > 0 ? Math.round((event.registered / event.capacity) * 100) : 0;

    return `
      <div class="event-card">
        <div class="event-card__header">
          <span class="badge badge--${this.getTypeBadgeClass(event.type)}">${Utils.escapeHtml(this.getTypeLabel(event.type))}</span>
          <span class="badge badge--${this.getStatusBadgeClass(event.status)}">${Utils.escapeHtml(this.getStatusLabel(event.status))}</span>
        </div>
        <h3 class="event-card__title">${Utils.escapeHtml(event.name)}</h3>
        <div class="event-card__meta">
          <div class="event-card__meta-item">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
            ${Utils.escapeHtml(Utils.formatDate(event.date))}
          </div>
          <div class="event-card__meta-item">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
            ${Utils.escapeHtml(event.location)}
          </div>
        </div>
        <div class="event-card__registration">
          <div class="event-card__registration-bar">
            <div class="event-card__registration-fill" style="width: ${registrationPercent}%"></div>
          </div>
          <div class="event-card__registration-text">${event.registered} / ${event.capacity} ${I18n.t('events.registered')}</div>
        </div>
        <div class="event-card__footer">
          <button class="btn btn--primary btn--sm" onclick="EventsPage.viewEvent(${event.id})">${I18n.t('common.viewDetails')}</button>
        </div>
      </div>
    `;
  },

  loadActivities() {
    const activities = EventsData.getActivities();
    const tbody = document.getElementById('activities-tbody');
    const emptyState = document.getElementById('activities-empty');

    if (activities.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = activities.map(activity => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(activity.name)}</div>
        </td>
        <td><span class="badge badge--${this.getTypeBadgeClass(activity.type)}">${Utils.escapeHtml(this.getTypeLabel(activity.type))}</span></td>
        <td>${Utils.escapeHtml(activity.instructor)}</td>
        <td>${Utils.escapeHtml(activity.schedule)}</td>
        <td>${activity.participants} / ${activity.capacity}</td>
        <td><span class="badge badge--${activity.status === 'active' ? 'success' : 'secondary'}">${Utils.escapeHtml(this.getActivityStatusLabel(activity.status))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="EventsPage.viewActivity(${activity.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="EventsPage.editActivity(${activity.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  showCreateEventModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('events.createEvent')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="create-event-form">
          <div class="form-group">
            <label class="form-label">${I18n.t('events.eventName')}</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.type')}</label>
            <select name="type" class="form-select" required>
              <option value="academic">${I18n.t('events.academic')}</option>
              <option value="sports">${I18n.t('events.sports')}</option>
              <option value="cultural">${I18n.t('events.cultural')}</option>
              <option value="social">${I18n.t('events.social')}</option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">تاريخ البداية</label>
              <input type="date" name="date" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">تاريخ النهاية</label>
              <input type="date" name="endDate" class="form-input" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.location')}</label>
            <input type="text" name="location" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('academic.capacity')}</label>
            <input type="number" name="capacity" class="form-input" required min="1" />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('activities.description')}</label>
            <textarea name="description" class="form-textarea" rows="3"></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="EventsPage.submitCreateEvent()">${I18n.t('events.createEvent')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitCreateEvent() {
    const form = document.getElementById('create-event-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const eventData = {
      name: formData.get('name'),
      type: formData.get('type'),
      date: formData.get('date'),
      endDate: formData.get('endDate'),
      location: formData.get('location'),
      capacity: parseInt(formData.get('capacity')),
      description: formData.get('description'),
      organizer: 'الإدارة'
    };

    EventsData.createEvent(eventData);
    Toast.show('تم إنشاء الفعالية بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadEvents();
  },

  showCreateActivityModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('events.createActivity')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="create-activity-form">
          <div class="form-group">
            <label class="form-label">${I18n.t('activities.activityName')}</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.type')}</label>
            <select name="type" class="form-select" required>
              <option value="sports">${I18n.t('events.sports')}</option>
              <option value="cultural">${I18n.t('events.cultural')}</option>
              <option value="academic">${I18n.t('events.academic')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.instructor')}</label>
            <input type="text" name="instructor" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('events.schedule')}</label>
            <input type="text" name="schedule" class="form-input" placeholder="مثال: الاثنين، الأربعاء - 3:00 م" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('academic.capacity')}</label>
            <input type="number" name="capacity" class="form-input" required min="1" />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('activities.description')}</label>
            <textarea name="description" class="form-textarea" rows="3"></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="EventsPage.submitCreateActivity()">${I18n.t('events.createActivity')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitCreateActivity() {
    const form = document.getElementById('create-activity-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const activityData = {
      name: formData.get('name'),
      type: formData.get('type'),
      instructor: formData.get('instructor'),
      schedule: formData.get('schedule'),
      capacity: parseInt(formData.get('capacity')),
      description: formData.get('description')
    };

    EventsData.createActivity(activityData);
    Toast.show('تم إنشاء النشاط بنجاح', 'success');
    Modal.close();
    this.loadActivities();
  },

  viewEvent(id) {
    const event = EventsData.getEventById(id);
    if (!event) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(event.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.type')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getTypeLabel(event.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.date')}:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(event.date))} - ${Utils.escapeHtml(Utils.formatDate(event.endDate))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.location')}:</span>
          <span class="detail-value">${Utils.escapeHtml(event.location)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">المنظم:</span>
          <span class="detail-value">${Utils.escapeHtml(event.organizer)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">عدد المسجلين:</span>
          <span class="detail-value">${event.registered} / ${event.capacity}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('common.status')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getStatusLabel(event.status))}</span>
        </div>
        <div style="margin-top: 1rem;">
          <h4 style="margin-bottom: 0.5rem;">${I18n.t('activities.description')}</h4>
          <p style="color: var(--color-text-secondary); line-height: 1.6;">${Utils.escapeHtml(event.description)}</p>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
        <button class="btn btn--primary" onclick="EventsPage.manageRegistrations(${event.id})">${I18n.t('events.manageRegistrations')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewActivity(id) {
    const activity = EventsData.getActivityById(id);
    if (!activity) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(activity.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.type')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getTypeLabel(activity.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.instructor')}:</span>
          <span class="detail-value">${Utils.escapeHtml(activity.instructor)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('events.schedule')}:</span>
          <span class="detail-value">${Utils.escapeHtml(activity.schedule)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('activities.participants')}:</span>
          <span class="detail-value">${activity.participants} / ${activity.capacity}</span>
        </div>
        <div style="margin-top: 1rem;">
          <h4 style="margin-bottom: 0.5rem;">${I18n.t('activities.description')}</h4>
          <p style="color: var(--color-text-secondary); line-height: 1.6;">${Utils.escapeHtml(activity.description)}</p>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  editEvent(id) {
    Toast.show('ميزة تعديل الفعالية متاحة قريباً', 'info');
  },

  editActivity(id) {
    Toast.show('ميزة تعديل النشاط متاحة قريباً', 'info');
  },

  deleteEvent(id) {
    if (confirm('هل أنت متأكد من حذف هذه الفعالية؟')) {
      EventsData.deleteEvent(id);
      Toast.show('تم حذف الفعالية بنجاح', 'success');
      this.loadStats();
      this.loadEvents();
    }
  },

  manageRegistrations(id) {
    Toast.show('ميزة إدارة التسجيلات متاحة قريباً', 'info');
  },

  showCalendarView() {
    Toast.show('ميزة عرض التقويم متاحة قريباً', 'info');
  },

  getTypeLabel(type) {
    const labels = {
      academic: I18n.t('events.academic'),
      sports: I18n.t('events.sports'),
      cultural: I18n.t('events.cultural'),
      social: I18n.t('events.social')
    };
    return labels[type] || type;
  },

  getTypeBadgeClass(type) {
    const classes = {
      academic: 'primary',
      sports: 'success',
      cultural: 'warning',
      social: 'info'
    };
    return classes[type] || 'secondary';
  },

  getStatusLabel(status) {
    const labels = {
      upcoming: I18n.t('events.upcoming'),
      ongoing: I18n.t('events.ongoing'),
      completed: I18n.t('events.completed'),
      cancelled: I18n.t('events.cancelled')
    };
    return labels[status] || status;
  },

  getActivityStatusLabel(status) {
    const labels = {
      active: I18n.t('common.active'),
      upcoming: I18n.t('events.upcoming'),
      completed: I18n.t('events.completed'),
      cancelled: I18n.t('events.cancelled')
    };
    return labels[status] || status;
  },

  getStatusBadgeClass(status) {
    const classes = {
      upcoming: 'info',
      ongoing: 'primary',
      completed: 'success',
      cancelled: 'danger'
    };
    return classes[status] || 'secondary';
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    EventsPage.init();
    I18n.apply();
  }
});
