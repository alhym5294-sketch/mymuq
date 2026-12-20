/* صفحة ملف الطالب — تبويبات لجميع الوحدات الفرعية */
const StudentProfilePage = {
  _student: null,

  init() {
    const params = new URLSearchParams(location.search);
    const id = params.get('id');
    this._student = StudentsData.getById(id);
    this.renderHero();
    this.renderOverview();
    this.renderParents();
    this.renderAttendance();
    this.renderAcademics();
    this.renderBehavior();
    this.renderMedical();
    this.renderDocuments();
    this.renderIdCard();
    Tabs.init();

    const tab = params.get('tab');
    if (tab) {
      const btn = document.querySelector(`[data-tab="${tab}"]`);
      btn?.click();
    }

    document.getElementById('btn-edit-student')?.addEventListener('click', () => {
      if (typeof EntityForms !== 'undefined') {
        EntityForms.openStudent((updated) => {
          this._student = updated;
          this.renderHero();
          this.renderOverview();
          this.renderParents();
        }, this._student);
      }
    });
  },

  renderHero() {
    const s = this._student;
    const name = StudentsData.displayName(s);
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('profile-avatar', Utils.getInitials(name));
    set('profile-name', name);
    set('profile-id', s.id);
    set('profile-grade', `${I18n.t('students.grade')} ${s.grade}-${Utils.sectionLabel(s.section)}`);
    const badge = document.getElementById('profile-status');
    if (badge) {
      const map = { active: 'active', pending: 'pending', withdrawn: 'inactive' };
      badge.className = `table__status table__status--${map[s.status] || 'inactive'}`;
      badge.textContent = I18n.t(s.status === 'active' ? 'common.active' : s.status === 'pending' ? 'common.pending' : 'students.withdrawn');
    }
  },

  renderOverview() {
    const s = this._student;
    const fields = [
      ['students.studentId', s.id],
      ['students.name', StudentsData.displayName(s)],
      ['students.grade', s.grade],
      ['students.section', s.section],
      ['students.parent', s.parent],
      ['students.phone', s.phone],
      ['profile.dob', s.dob],
      ['profile.gender', s.gender === 'M' ? I18n.t('profile.male') : I18n.t('profile.female')],
      ['profile.nationality', s.nationality],
      ['students.enrolled', s.enrolled]
    ];
    const grid = document.getElementById('overview-grid');
    if (!grid) return;
    grid.innerHTML = fields.map(([label, value]) => `
      <div class="info-item">
        <div class="info-item__label" data-i18n="${label}">${I18n.t(label)}</div>
        <div class="info-item__value">${Utils.escapeHtml(String(value))}</div>
      </div>
    `).join('');
  },

  renderParents() {
    const s = this._student;
    const el = document.getElementById('parents-content');
    if (!el) return;
    el.innerHTML = `
      <div class="info-grid">
        <div class="card card--flat border">
          <div class="card__body">
            <div class="overline mb-4" data-i18n="profile.father">${I18n.t('profile.father')}</div>
            <div class="info-item mb-4">
              <div class="info-item__label" data-i18n="students.name">${I18n.t('students.name')}</div>
              <div class="info-item__value">${Utils.escapeHtml(s.parent)}</div>
            </div>
            <div class="info-item mb-4">
              <div class="info-item__label" data-i18n="students.phone">${I18n.t('students.phone')}</div>
              <div class="info-item__value" dir="ltr">${Utils.escapeHtml(s.phone)}</div>
            </div>
            <div class="info-item">
              <div class="info-item__label" data-i18n="profile.occupation">${I18n.t('profile.occupation')}</div>
              <div class="info-item__value" data-i18n="profile.occupationDemo">${I18n.t('profile.occupationDemo')}</div>
            </div>
          </div>
        </div>
        <div class="card card--flat border">
          <div class="card__body">
            <div class="overline mb-4" data-i18n="profile.mother">${I18n.t('profile.mother')}</div>
            <div class="info-item mb-4">
              <div class="info-item__label" data-i18n="students.name">${I18n.t('students.name')}</div>
              <div class="info-item__value" data-i18n="profile.motherDemo">${I18n.t('profile.motherDemo')}</div>
            </div>
            <div class="info-item mb-4">
              <div class="info-item__label" data-i18n="students.phone">${I18n.t('students.phone')}</div>
              <div class="info-item__value" dir="ltr">0770 987 6543</div>
            </div>
            <div class="info-item">
              <div class="info-item__label" data-i18n="profile.emergency">${I18n.t('profile.emergency')}</div>
              <div class="info-item__value" data-i18n="common.yes">${I18n.t('common.yes')}</div>
            </div>
          </div>
        </div>
      </div>
      <div class="card card--flat border mt-4">
        <div class="card__body">
          <div class="overline mb-4" data-i18n="profile.address">${I18n.t('profile.address')}</div>
          <p class="text-sm text-secondary" data-i18n="profile.addressDemo">${I18n.t('profile.addressDemo')}</p>
        </div>
      </div>
    `;
  },

  renderAttendance() {
    const el = document.getElementById('attendance-content');
    if (!el) return;
    const rows = [
      { date: '2025-07-13', status: 'present' },
      { date: '2025-07-12', status: 'present' },
      { date: '2025-07-11', status: 'late' },
      { date: '2025-07-10', status: 'present' },
      { date: '2025-07-09', status: 'absent' },
      { date: '2025-07-08', status: 'present' },
      { date: '2025-07-07', status: 'present' }
    ];
    el.innerHTML = `
      <div class="attendance-stats mb-6">
        <div class="attendance-stat"><div class="attendance-stat__value text-success">94%</div><div class="attendance-stat__label" data-i18n="dashboard.present">${I18n.t('dashboard.present')}</div></div>
        <div class="attendance-stat"><div class="attendance-stat__value text-danger">4%</div><div class="attendance-stat__label" data-i18n="dashboard.absent">${I18n.t('dashboard.absent')}</div></div>
        <div class="attendance-stat"><div class="attendance-stat__value text-warning">2%</div><div class="attendance-stat__label" data-i18n="dashboard.late">${I18n.t('dashboard.late')}</div></div>
      </div>
      <div class="table-wrapper">
        <table class="table table--compact">
          <thead><tr>
            <th data-i18n="profile.date">${I18n.t('profile.date')}</th>
            <th data-i18n="common.status">${I18n.t('common.status')}</th>
          </tr></thead>
          <tbody>
            ${rows.map(r => {
              const cls = r.status === 'present' ? 'active' : r.status === 'late' ? 'pending' : 'inactive';
              const key = r.status === 'present' ? 'dashboard.present' : r.status === 'late' ? 'dashboard.late' : 'dashboard.absent';
              return `<tr><td>${r.date}</td><td><span class="table__status table__status--${cls}" data-i18n="${key}">${I18n.t(key)}</span></td></tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    `;
  },

  renderAcademics() {
    const el = document.getElementById('academics-content');
    if (!el) return;
    const subjects = [
      { name: 'profile.math', score: 88, grade: 'A' },
      { name: 'profile.arabic', score: 92, grade: 'A+' },
      { name: 'profile.science', score: 78, grade: 'B+' },
      { name: 'profile.english', score: 85, grade: 'A' },
      { name: 'profile.islamic', score: 95, grade: 'A+' },
      { name: 'profile.social', score: 81, grade: 'A-' }
    ];
    el.innerHTML = `
      <div class="table-wrapper">
        <table class="table">
          <thead><tr>
            <th data-i18n="profile.subject">${I18n.t('profile.subject')}</th>
            <th data-i18n="profile.score">${I18n.t('profile.score')}</th>
            <th data-i18n="profile.letterGrade">${I18n.t('profile.letterGrade')}</th>
            <th data-i18n="profile.progress">${I18n.t('profile.progress')}</th>
          </tr></thead>
          <tbody>
            ${subjects.map(sub => `
              <tr>
                <td data-i18n="${sub.name}">${I18n.t(sub.name)}</td>
                <td class="table__cell--numeric">${sub.score}</td>
                <td><span class="table__status table__status--active">${sub.grade}</span></td>
                <td style="min-width:120px"><div class="progress progress--sm"><div class="progress__bar" style="width:${sub.score}%"></div></div></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    `;
  },

  renderBehavior() {
    const el = document.getElementById('behavior-content');
    if (!el) return;
    el.innerHTML = `
      <div class="alert alert--success mb-4">
        <span class="alert__icon">${Icons.get('check-circle', 'icon-md')}</span>
        <div class="alert__content"><div class="alert__title" data-i18n="profile.behaviorGood">${I18n.t('profile.behaviorGood')}</div>
        <div class="alert__message" data-i18n="profile.behaviorGoodDesc">${I18n.t('profile.behaviorGoodDesc')}</div></div>
      </div>
      <div class="table-wrapper">
        <table class="table table--compact">
          <thead><tr>
            <th data-i18n="profile.date">${I18n.t('profile.date')}</th>
            <th data-i18n="profile.incident">${I18n.t('profile.incident')}</th>
            <th data-i18n="common.status">${I18n.t('common.status')}</th>
          </tr></thead>
          <tbody>
            <tr>
              <td>2025-05-12</td>
              <td data-i18n="profile.incident1">${I18n.t('profile.incident1')}</td>
              <td><span class="table__status table__status--active" data-i18n="profile.resolved">${I18n.t('profile.resolved')}</span></td>
            </tr>
            <tr>
              <td>2025-03-02</td>
              <td data-i18n="profile.incident2">${I18n.t('profile.incident2')}</td>
              <td><span class="table__status table__status--active" data-i18n="profile.resolved">${I18n.t('profile.resolved')}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    `;
  },

  renderMedical() {
    const s = this._student;
    const el = document.getElementById('medical-content');
    if (!el) return;
    el.innerHTML = `
      <div class="info-grid">
        <div class="info-item"><div class="info-item__label" data-i18n="profile.bloodType">${I18n.t('profile.bloodType')}</div><div class="info-item__value">${Utils.bloodLabel(s.blood)}</div></div>
        <div class="info-item"><div class="info-item__label" data-i18n="profile.allergies">${I18n.t('profile.allergies')}</div><div class="info-item__value" data-i18n="profile.allergiesDemo">${I18n.t('profile.allergiesDemo')}</div></div>
        <div class="info-item"><div class="info-item__label" data-i18n="profile.conditions">${I18n.t('profile.conditions')}</div><div class="info-item__value" data-i18n="profile.none">${I18n.t('profile.none')}</div></div>
        <div class="info-item"><div class="info-item__label" data-i18n="profile.doctor">${I18n.t('profile.doctor')}</div><div class="info-item__value" data-i18n="profile.doctorDemo">${I18n.t('profile.doctorDemo')}</div></div>
      </div>
    `;
  },

  renderDocuments() {
    const el = document.getElementById('documents-content');
    if (!el) return;
    const docs = [
      { key: 'profile.docBirth', meta: 'مستند · 240 كيلوبايت' },
      { key: 'profile.docId', meta: 'مستند · 180 كيلوبايت' },
      { key: 'profile.docPhoto', meta: 'صورة · 95 كيلوبايت' },
      { key: 'profile.docReport', meta: 'مستند · 410 كيلوبايت' }
    ];
    el.innerHTML = `<div class="doc-list">${docs.map(d => `
      <div class="doc-item">
        <div class="doc-item__icon">${Icons.get('file-text', 'icon-md')}</div>
        <div class="flex-1">
          <div class="doc-item__name" data-i18n="${d.key}">${I18n.t(d.key)}</div>
          <div class="doc-item__meta">${d.meta}</div>
        </div>
        <button class="btn btn--ghost btn--sm">${Icons.get('download', 'icon-sm')}</button>
      </div>
    `).join('')}</div>`;
  },

  renderIdCard() {
    const s = this._student;
    const name = StudentsData.displayName(s);
    const el = document.getElementById('idcard-content');
    if (!el) return;
    el.innerHTML = `
      <div class="id-card">
        <div class="id-card__header">
          <span data-i18n="app.name">${I18n.t('app.name')}</span>
          <span data-i18n="profile.studentIdCard">${I18n.t('profile.studentIdCard')}</span>
        </div>
        <div class="id-card__body">
          <div class="id-card__photo">${Utils.getInitials(name)}</div>
          <div>
            <div class="id-card__name">${Utils.escapeHtml(name)}</div>
            <div class="id-card__row">${I18n.t('students.grade')} ${Utils.escapeHtml(s.grade)}-${Utils.escapeHtml(Utils.sectionLabel(s.section))}</div>
            <div class="id-card__row">${Utils.escapeHtml(s.dob)}</div>
            <div class="id-card__row">${Utils.escapeHtml(Utils.bloodLabel(s.blood))}</div>
          </div>
        </div>
        <div class="id-card__footer">${Utils.escapeHtml(s.id)}</div>
      </div>
      <div class="flex justify-center gap-2 mt-6">
        <button class="btn btn--secondary" id="btn-print-id" data-i18n="profile.printId">${I18n.t('profile.printId')}</button>
        <button class="btn btn--primary" data-i18n="common.download">${I18n.t('common.export')}</button>
      </div>
    `;
    document.getElementById('btn-print-id')?.addEventListener('click', () => window.print());
  }
};
