/* منطق صفحة الاجتماعات */
const Meetings = {
  currentTab: 'upcoming',

  init() {
    this.bindEvents();
    this.renderStats();
    this.renderMeetings();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-add-meeting')?.addEventListener('click', () => {
      this.showAddMeetingModal();
    });

    document.getElementById('btn-export')?.addEventListener('click', () => {
      this.exportData();
    });
  },

  initTabs() {
    const tabs = document.querySelectorAll('[data-tab]');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        const tabId = tab.getAttribute('data-tab');
        this.switchTab(tabId);
      });
    });
  },

  switchTab(tabId) {
    this.currentTab = tabId;
    document.querySelectorAll('[data-tab]').forEach(tab => {
      tab.classList.toggle('tab--active', tab.getAttribute('data-tab') === tabId);
    });
    this.renderMeetings();
  },

  renderStats() {
    const stats = MeetingsData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-upcoming').textContent = stats.upcoming;
    document.getElementById('stat-past').textContent = stats.past;
    document.getElementById('stat-cancelled').textContent = stats.cancelled;
  },

  renderMeetings() {
    const tbody = document.getElementById('meetings-tbody');
    const emptyState = document.getElementById('meetings-empty');
    const search = document.getElementById('meeting-search')?.value || '';
    const typeFilter = document.getElementById('filter-type')?.value || '';

    let meetings = MeetingsData.getMeetings();

    // تطبيق البحث
    if (search) {
      const q = search.toLowerCase();
      meetings = meetings.filter(m => 
        m.title.toLowerCase().includes(q) ||
        m.location.toLowerCase().includes(q)
      );
    }

    // تصفية حسب النوع
    if (typeFilter) {
      meetings = meetings.filter(m => m.type === typeFilter);
    }

    // تصفية حسب التبويب
    const today = new Date().toISOString().split('T')[0];
    if (this.currentTab === 'upcoming') {
      meetings = meetings.filter(m => m.date >= today && m.status === 'upcoming');
    } else if (this.currentTab === 'past') {
      meetings = meetings.filter(m => m.date < today || m.status === 'completed');
    }

    if (meetings.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = meetings.map(meeting => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(meeting.title)}</div>
          <div style="font-size: 0.875rem; color: var(--color-text-muted);">${Utils.escapeHtml(meeting.id)}</div>
        </td>
        <td>${Utils.escapeHtml(meeting.date)}</td>
        <td>${Utils.escapeHtml(meeting.time)}</td>
        <td>${Utils.escapeHtml(meeting.location)}</td>
        <td>
          <span class="badge badge--info">${meeting.attendees.length} ${I18n.t('meetings.attendees')}</span>
        </td>
        <td>
          <span class="badge badge--${this.getStatusBadgeClass(meeting.status)}">
            ${Utils.escapeHtml(this.getStatusLabel(meeting.status))}
          </span>
        </td>
        <td>
          <div style="display: flex; gap: 0.5rem;">
            <button class="btn btn--link btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button>
            <button class="btn btn--link btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button>
            <button class="btn btn--link btn--sm btn--danger" data-i18n="common.delete">${I18n.t('common.delete')}</button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  getStatusLabel(status) {
    const key = `meetings.${status}`;
    const label = I18n.t(key);
    return label === key ? status : label;
  },

  getTypeLabel(type) {
    const key = `meetings.${type}`;
    const label = I18n.t(key);
    return label === key ? type : label;
  },

  getStatusBadgeClass(status) {
    const classes = {
      upcoming: 'info',
      scheduled: 'info',
      completed: 'success',
      cancelled: 'danger'
    };
    return classes[status] || 'default';
  },

  showAddMeetingModal() {
    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="meetings.addMeeting">${I18n.t('meetings.addMeeting')}</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="meeting-form">
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.meetingTitle">${I18n.t('meetings.meetingTitle')}</label>
            <input type="text" name="title" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.date">${I18n.t('meetings.date')}</label>
            <input type="date" name="date" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.time">${I18n.t('meetings.time')}</label>
            <input type="time" name="time" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.duration">${I18n.t('meetings.duration')} (بالدقائق)</label>
            <input type="number" name="duration" class="form-input" value="60" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.location">${I18n.t('meetings.location')}</label>
            <input type="text" name="location" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.type">${I18n.t('meetings.type')}</label>
            <select name="type" class="form-select" required>
              <option value="staff" data-i18n="meetings.staff">${I18n.t('meetings.staff')}</option>
              <option value="parent" data-i18n="meetings.parent">${I18n.t('meetings.parent')}</option>
              <option value="student" data-i18n="meetings.student">${I18n.t('meetings.student')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="meetings.agenda">${I18n.t('meetings.agenda')}</label>
            <textarea name="agenda" class="form-input" rows="3"></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" id="btn-save-meeting" data-i18n="common.save">${I18n.t('common.save')}</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-save-meeting')?.addEventListener('click', () => {
      const form = document.getElementById('meeting-form');
      const formData = new FormData(form);

      const meeting = {
        title: formData.get('title'),
        date: formData.get('date'),
        time: formData.get('time'),
        duration: parseInt(formData.get('duration')),
        location: formData.get('location'),
        type: formData.get('type'),
        attendees: [],
        agenda: formData.get('agenda'),
        notes: ''
      };

      MeetingsData.addMeeting(meeting);
      Modal.close();
      this.renderStats();
      this.renderMeetings();
      Toast.show(I18n.t('meetings.meetingAdded'), 'success');
    });
  },

  exportData() {
    const meetings = MeetingsData.getMeetings();
    const csv = [
      ['الرقم', 'العنوان', 'التاريخ', 'الوقت', 'الموقع', 'النوع', 'الحالة'].join(','),
      ...meetings.map(m => [m.id, m.title, m.date, m.time, m.location, this.getTypeLabel(m.type), this.getStatusLabel(m.status)].map(c => Utils.csvCell(c)).join(','))
    ].join('\n');

    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'تصدير-الاجتماعات.csv';
    a.click();
    URL.revokeObjectURL(url);

    Toast.show('تم تصدير الاجتماعات بنجاح', 'success');
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('meetings-tabs')) {
    await I18n.init();
    Meetings.init();
    I18n.apply();
  }
});
