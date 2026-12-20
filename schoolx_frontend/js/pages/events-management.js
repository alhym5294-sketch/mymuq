/* إدارة الفعاليات والأنشطة */
const EventsManagementPage = {
  _initialized: false,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.bindEvents();
    this.renderStats();
    this.renderUpcoming();
  },

  bindEvents() {
    document.getElementById('btn-create-event')?.addEventListener('click', () => {
      this.showCreateEventModal();
    });
    document.getElementById('btn-calendar')?.addEventListener('click', () => {
      if (window.Toast) Toast.show('عرض التقويم قيد التطوير', 'info');
    });
  },

  renderStats() {
    if (typeof EventsData === 'undefined') return;
    const stats = EventsData.getStats ? EventsData.getStats() : {};
    const set = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.textContent = v; };
    set('stat-active-events', stats.active ?? stats.total);
    set('stat-participants', stats.participants ?? stats.totalParticipants);
    set('stat-activities', stats.activities ?? (EventsData.getActivities ? EventsData.getActivities().length : undefined));
    set('stat-upcoming', (EventsData.getUpcomingEvents ? EventsData.getUpcomingEvents().length : undefined));
  },

  renderUpcoming() {
    if (typeof EventsData === 'undefined') return;
    const container = document.querySelector('.events-list');
    if (!container) return;
    const upcoming = EventsData.getUpcomingEvents ? EventsData.getUpcomingEvents() : [];
    if (!upcoming.length) return;

    container.innerHTML = upcoming.slice(0, 5).map(ev => {
      const d = ev.date ? new Date(ev.date) : null;
      const day = d ? d.getDate() : '—';
      const month = d ? d.toLocaleDateString('ar-IQ', { month: 'long' }) : '';
      return `
        <div class="event-card">
          <div class="event-card__date">
            <div class="event-card__day">${Utils.escapeHtml(day)}</div>
            <div class="event-card__month">${Utils.escapeHtml(month)}</div>
          </div>
          <div class="event-card__content">
            <div class="event-card__title">${Utils.escapeHtml(ev.title || ev.name || '')}</div>
            <div class="event-card__type">${Utils.escapeHtml(ev.type || '')}</div>
            <div class="event-card__location">${Utils.escapeHtml(ev.location || '')}</div>
          </div>
          <div class="event-card__status">
            <span class="badge badge--success">${ev.status === 'completed' ? 'مكتملة' : 'مجدولة'}</span>
          </div>
        </div>`;
    }).join('');
  },

  showCreateEventModal() {
    const html = `
      <div class="modal__header">
        <h3 class="modal__title">إنشاء فعالية جديدة</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="event-form">
          <div class="form-group">
            <label class="form-label">عنوان الفعالية</label>
            <input type="text" name="title" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">النوع</label>
            <select name="type" class="form-select">
              <option value="academic">مسابقة أكاديمية</option>
              <option value="sports">نشاط رياضي</option>
              <option value="cultural">فعالية ثقافية</option>
              <option value="entertainment">فعالية ترفيهية</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">التاريخ</label>
            <input type="date" name="date" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">الموقع</label>
            <input type="text" name="location" class="form-input" />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" id="btn-save-event">حفظ</button>
      </div>`;

    if (window.Modal && Modal.show) {
      Modal.show(html);
      document.getElementById('btn-save-event')?.addEventListener('click', () => {
        const form = document.getElementById('event-form');
        if (!form) return;
        const data = Object.fromEntries(new FormData(form).entries());
        if (typeof EventsData !== 'undefined' && EventsData.createEvent) {
          EventsData.createEvent({ ...data, status: 'scheduled' });
        }
        Modal.close();
        this.renderStats();
        this.renderUpcoming();
        if (window.Toast) Toast.show('تم إنشاء الفعالية بنجاح', 'success');
      });
    } else if (window.Toast) {
      Toast.show('إنشاء الفعاليات قيد التطوير', 'info');
    }
  }
};
