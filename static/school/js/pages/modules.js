/* بقية متحكمات الصفحات — كل منها يصدّر كائناً عاماً بدايته Page وله دالة init */

/* ——— المعلمون ——— */
const TeachersPage = {
  _q: '', _status: '', _page: 1, _per: 8,
  init() {
    this.bind();
    this.render();
  },
  bind() {
    document.getElementById('t-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this._page = 1; this.render(); }, 200));
    document.getElementById('t-status')?.addEventListener('change', e => { this._status = e.target.value; this._page = 1; this.render(); });
    document.getElementById('t-add')?.addEventListener('click', () => {
      if (typeof EntityForms !== 'undefined') {
        EntityForms.openTeacher(() => this.render());
      }
    });
  },
  filtered() {
    return TeachersData.list.filter(t => {
      const q = !this._q || [t.name, t.nameAr, t.id, t.subject].some(v => v.toLowerCase().includes(this._q));
      const s = !this._status || t.status === this._status;
      return q && s;
    });
  },
  render() {
    const box = document.getElementById('t-tbody');
    const empty = document.getElementById('t-empty');
    const pag = document.getElementById('t-pagination');
    const items = this.filtered();
    document.getElementById('t-stat-total').textContent = TeachersData.list.length;
    document.getElementById('t-stat-active').textContent = TeachersData.list.filter(t => t.status === 'active').length;
    const state = ListHelper.paginate(items, this._page, this._per);
    this._page = state.page;
    if (!state.total) { box.innerHTML = ''; empty?.removeAttribute('hidden'); pag.innerHTML = ''; return; }
    empty?.setAttribute('hidden', '');
    box.innerHTML = state.slice.map(t => `<tr>
      <td><div class="table__avatar-cell"><div class="table__avatar">${Utils.getInitials(TeachersData.display(t))}</div>
      <div><div class="font-medium">${Utils.escapeHtml(TeachersData.display(t))}</div><div class="caption">${t.id}</div></div></div></td>
      <td>${Utils.escapeHtml(TeachersData.subject(t))}</td>
      <td dir="ltr">${t.phone}</td>
      <td>${t.years}</td>
      <td>${ListHelper.statusBadge(t.status)}</td>
      <td class="table__cell--actions">
        <div class="btn-group">
          <a class="btn btn--ghost btn--sm" href="teacher-profile.html?id=${t.id}" data-i18n="common.view">${I18n.t('common.view')}</a>
          <button type="button" class="btn btn--ghost btn--sm" data-edit="${t.id}" data-i18n="common.edit">${I18n.t('common.edit')}</button>
        </div>
      </td>
    </tr>`).join('');
    
    box.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (typeof EntityForms !== 'undefined') {
          const t = TeachersData.getById(btn.getAttribute('data-edit'));
          EntityForms.openTeacher(() => this.render(), t);
        }
      });
    });

    ListHelper.renderPagination(pag, state, p => { this._page = p; this.render(); });
  }
};

const TeacherProfilePage = {
  init() {
    const t = TeachersData.getById(new URLSearchParams(location.search).get('id'));
    const name = TeachersData.display(t);
    document.getElementById('tp-avatar').textContent = Utils.getInitials(name);
    document.getElementById('tp-name').textContent = name;
    document.getElementById('tp-meta').textContent = `${t.id} · ${TeachersData.subject(t)}`;
    document.getElementById('tp-overview').innerHTML = `
      <div class="info-grid">
        ${[['teachers.id', t.id], ['students.name', name], ['teachers.subject', TeachersData.subject(t)],
           ['auth.email', t.email], ['students.phone', t.phone], ['teachers.experience', t.years + ' ' + I18n.t('teachers.years')],
           ['common.status', I18n.t(t.status === 'active' ? 'common.active' : 'common.inactive')]]
          .map(([k, v]) => `<div class="info-item"><div class="info-item__label" data-i18n="${k}">${I18n.t(k)}</div><div class="info-item__value">${Utils.escapeHtml(String(v))}</div></div>`).join('')}
      </div>`;
    document.getElementById('tp-attendance').innerHTML = `
      <div class="attendance-stats mb-4">
        <div class="attendance-stat"><div class="attendance-stat__value text-success">${t.attendance}%</div><div class="attendance-stat__label" data-i18n="dashboard.present">${I18n.t('dashboard.present')}</div></div>
        <div class="attendance-stat"><div class="attendance-stat__value">${100 - t.attendance}%</div><div class="attendance-stat__label" data-i18n="dashboard.absent">${I18n.t('dashboard.absent')}</div></div>
        <div class="attendance-stat"><div class="attendance-stat__value text-info">${t.years}</div><div class="attendance-stat__label" data-i18n="teachers.experience">${I18n.t('teachers.experience')}</div></div>
      </div>
      <div class="progress progress--lg"><div class="progress__bar progress__bar--success" style="width:${t.attendance}%"></div></div>`;
    document.getElementById('tp-performance').innerHTML = `
      <div class="kpi-card mb-4"><div class="kpi-card__label" data-i18n="teachers.rating">${I18n.t('teachers.rating')}</div>
      <div class="kpi-card__value">${t.performance} / 5</div></div>
      <div class="alert alert--info"><div class="alert__content"><div class="alert__message" data-i18n="teachers.perfNote">${I18n.t('teachers.perfNote')}</div></div></div>`;
      
    document.getElementById('tp-edit')?.addEventListener('click', () => {
      if (typeof EntityForms !== 'undefined') {
        EntityForms.openTeacher(() => this.init(), t);
      }
    });
  }
};

/* ——— الأكاديمي ——— */
const ClassesPage = {
  init() {
    this.renderYears();
    this.renderStages();
    this.renderClasses();
    this.renderSections();
  },
  renderYears() {
    const el = document.getElementById('ac-years');
    if (!el) return;
    el.innerHTML = `<div class="table-wrapper"><table class="table"><thead><tr>
      <th data-i18n="academic.year">${I18n.t('academic.year')}</th><th data-i18n="academic.start">${I18n.t('academic.start')}</th>
      <th data-i18n="academic.end">${I18n.t('academic.end')}</th><th data-i18n="common.status">${I18n.t('common.status')}</th></tr></thead>
      <tbody>${AcademicData.years.map(y => `<tr><td class="font-medium">${y.name}</td><td>${y.start}</td><td>${y.end}</td>
      <td>${ListHelper.statusBadge(y.status === 'active' ? 'active' : 'closed')}</td></tr>`).join('')}</tbody></table></div>`;
  },
  renderStages() {
    const el = document.getElementById('ac-stages');
    if (!el) return;
    el.innerHTML = `<div class="table-wrapper"><table class="table"><thead><tr>
      <th data-i18n="academic.stage">${I18n.t('academic.stage')}</th><th data-i18n="academic.grades">${I18n.t('academic.grades')}</th></tr></thead>
      <tbody>${AcademicData.stages.map(s => `<tr><td>${I18n.isRTL() ? s.nameAr : s.name}</td><td>${s.grades}</td></tr>`).join('')}</tbody></table></div>`;
  },
  renderClasses() {
    const el = document.getElementById('ac-classes');
    if (!el) return;
    el.innerHTML = `<div class="table-wrapper"><table class="table"><thead><tr>
      <th data-i18n="common.id">${I18n.t("common.id")}</th><th data-i18n="students.grade">${I18n.t('students.grade')}</th><th data-i18n="students.section">${I18n.t('students.section')}</th>
      <th data-i18n="nav.students">${I18n.t('nav.students')}</th><th data-i18n="nav.teachers">${I18n.t('nav.teachers')}</th><th data-i18n="academic.room">${I18n.t('academic.room')}</th></tr></thead>
      <tbody>${AcademicData.classes.map(c => `<tr><td>${c.id}</td><td>${c.grade}</td><td>${Utils.sectionLabel(c.section)}</td><td>${c.students}</td><td>${c.teacher}</td><td>${c.room}</td></tr>`).join('')}</tbody></table></div>`;
  },
  renderSections() {
    const el = document.getElementById('ac-sections');
    if (!el) return;
    el.innerHTML = `<div class="table-wrapper"><table class="table"><thead><tr>
      <th data-i18n="students.section">${I18n.t('students.section')}</th><th data-i18n="academic.capacity">${I18n.t('academic.capacity')}</th></tr></thead>
      <tbody>${AcademicData.sections.map(s => `<tr><td>${s.name}</td><td>${s.capacity}</td></tr>`).join('')}</tbody></table></div>`;
  }
};

const SubjectsPage = {
  _q: '', _stage: '',
  init() {
    document.getElementById('sub-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('sub-stage')?.addEventListener('change', e => { this._stage = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = AcademicData.subjects.filter(s => {
      const q = !this._q || [s.code, s.name, s.nameAr].some(v => v.toLowerCase().includes(this._q));
      const st = !this._stage || s.stage === this._stage;
      return q && st;
    });
    const empty = document.getElementById('sub-empty');
    const tbody = document.getElementById('sub-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('sub-total').textContent = AcademicData.subjects.length;
    document.getElementById('sub-primary').textContent = AcademicData.subjects.filter(s => s.stage === 'Primary').length;
    document.getElementById('sub-secondary').textContent = AcademicData.subjects.filter(s => s.stage === 'Secondary').length;
    document.getElementById('sub-hours').textContent = AcademicData.subjects.reduce((sum, s) => sum + s.hours, 0);
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    const stageLabels = { All: I18n.t('common.all'), Primary: I18n.t('subjects.primary'), Secondary: I18n.t('subjects.secondary') };
    tbody.innerHTML = items.map(s => `<tr>
      <td class="font-medium">${Utils.subjectCodeLabel(s.code)}</td>
      <td>${I18n.isRTL() ? s.nameAr : s.name}</td>
      <td>${stageLabels[s.stage] || s.stage}</td>
      <td class="table__cell--numeric">${s.hours}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button></td>
    </tr>`).join('');
  }
};

const TimetablesPage = {
  init() {
    this.render();
    document.getElementById('tt-view-type')?.addEventListener('change', (e) => this.onViewChange(e.target.value));
  },
  onViewChange(type) {
    const target = document.getElementById('tt-target');
    if (!target) return;
    if (type === 'teacher') {
      target.innerHTML = TeachersData.list.map(t => `<option value="${t.id}">${TeachersData.display(t)}</option>`).join('');
    } else {
      target.innerHTML = AcademicData.classes.map(c => `<option value="${c.id}">${c.grade}-${Utils.sectionLabel(c.section)}</option>`).join('');
    }
  },
  render() {
    const el = document.getElementById('tt-body');
    const days = AcademicData.timetable;
    el.innerHTML = days.map(d => `
      <div class="card mb-4">
        <div class="card__header"><h3 class="card__title">${I18n.isRTL() ? d.dayAr : d.day}</h3></div>
        <div class="card__body"><div class="quick-actions" style="grid-template-columns:repeat(auto-fit,minmax(120px,1fr))">
          ${d.periods.map((p, i) => `<div class="stat-mini"><div class="stat-mini__label">${I18n.t('timetables.period')} ${i + 1}</div><div class="stat-mini__value" style="font-size:var(--text-sm)">${p}</div></div>`).join('')}
        </div></div>
      </div>`).join('');
  }
};

const HomeworkPage = {
  _q: '', _class: '', _status: '',
  init() {
    document.getElementById('hw-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('hw-class')?.addEventListener('change', e => { this._class = e.target.value; this.render(); });
    document.getElementById('hw-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = AcademicData.homework.filter(h => {
      const q = !this._q || [h.title, h.titleAr, h.subject].some(v => v.toLowerCase().includes(this._q));
      const c = !this._class || h.class === this._class;
      const s = !this._status || h.status === this._status;
      return q && c && s;
    });
    const empty = document.getElementById('hw-empty');
    const tbody = document.getElementById('hw-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('hw-total').textContent = AcademicData.homework.length;
    document.getElementById('hw-pending').textContent = AcademicData.homework.filter(h => h.status === 'pending').length;
    document.getElementById('hw-submitted').textContent = AcademicData.homework.filter(h => h.status === 'submitted').length;
    document.getElementById('hw-overdue').textContent = AcademicData.homework.filter(h => h.status === 'overdue').length;
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    tbody.innerHTML = items.map(h => `<tr>
      <td class="font-medium">${I18n.isRTL() ? h.titleAr : h.title}</td>
      <td>${Utils.classLabel(h.class)}</td><td>${h.subject}</td><td>${h.due}</td>
      <td>${ListHelper.statusBadge(h.status)}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button></td>
    </tr>`).join('');
  }
};

const ExamsPage = {
  _q: '', _class: '', _status: '',
  init() {
    document.getElementById('ex-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('ex-class')?.addEventListener('change', e => { this._class = e.target.value; this.render(); });
    document.getElementById('ex-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = AcademicData.exams.filter(e => {
      const q = !this._q || [e.name, e.nameAr].some(v => v.toLowerCase().includes(this._q));
      const c = !this._class || e.class === this._class;
      const s = !this._status || e.status === this._status;
      return q && c && s;
    });
    const empty = document.getElementById('ex-empty');
    const tbody = document.getElementById('ex-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('ex-total').textContent = AcademicData.exams.length;
    document.getElementById('ex-scheduled').textContent = AcademicData.exams.filter(e => e.status === 'scheduled').length;
    document.getElementById('ex-completed').textContent = AcademicData.exams.filter(e => e.status === 'completed').length;
    document.getElementById('ex-month').textContent = AcademicData.exams.filter(e => e.date.includes('2025-01')).length;
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    tbody.innerHTML = items.map(e => `<tr>
      <td class="font-medium">${I18n.isRTL() ? e.nameAr : e.name}</td>
      <td>${Utils.classLabel(e.class)}</td><td>${e.date}</td><td>${ListHelper.statusBadge(e.status)}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button></td>
    </tr>`).join('');
  }
};

const GradesPage = {
  _q: '', _class: '', _subject: '',
  init() {
    document.getElementById('gr-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('gr-class')?.addEventListener('change', e => { this._class = e.target.value; this.render(); });
    document.getElementById('gr-subject')?.addEventListener('change', e => { this._subject = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = AcademicData.grades.filter(g => {
      const q = !this._q || [g.student, g.studentAr, g.subject].some(v => v.toLowerCase().includes(this._q));
      const c = !this._class || g.class === this._class;
      const s = !this._subject || g.subject === this._subject;
      return q && c && s;
    });
    const empty = document.getElementById('gr-empty');
    const tbody = document.getElementById('gr-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('gr-total').textContent = AcademicData.grades.length;
    const avg = Math.round(AcademicData.grades.reduce((sum, g) => sum + g.score, 0) / AcademicData.grades.length);
    document.getElementById('gr-avg').textContent = avg;
    document.getElementById('gr-high').textContent = Math.max(...AcademicData.grades.map(g => g.score));
    document.getElementById('gr-low').textContent = AcademicData.grades.filter(g => g.score < avg).length;
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    tbody.innerHTML = items.map(g => `<tr>
      <td>${I18n.isRTL() ? g.studentAr : g.student}</td>
      <td>${Utils.classLabel(g.class)}</td><td>${g.subject}</td>
      <td class="table__cell--numeric font-semibold">${g.score}</td><td>${g.term}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button></td>
    </tr>`).join('');
  }
};

const CertificatesPage = {
  _q: '', _type: '', _status: '',
  init() {
    document.getElementById('cert-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('cert-type')?.addEventListener('change', e => { this._type = e.target.value; this.render(); });
    document.getElementById('cert-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = AcademicData.certificates.filter(c => {
      const q = !this._q || [c.student, c.studentAr, c.id].some(v => v.toLowerCase().includes(this._q));
      const t = !this._type || c.type === this._type;
      const s = !this._status || c.status === this._status;
      return q && t && s;
    });
    const empty = document.getElementById('cert-empty');
    const grid = document.getElementById('cert-grid');
    
    // تحديث الإحصاءات
    document.getElementById('cert-total').textContent = AcademicData.certificates.length;
    document.getElementById('cert-issued').textContent = AcademicData.certificates.filter(c => c.status === 'issued').length;
    document.getElementById('cert-pending').textContent = AcademicData.certificates.filter(c => c.status === 'pending').length;
    document.getElementById('cert-year').textContent = AcademicData.certificates.filter(c => c.year === '2025').length;
    
    if (!items.length) { grid.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    grid.innerHTML = items.map(c => `
      <div class="card card--hover">
        <div class="card__body">
          <div class="overline mb-2">${I18n.isRTL() ? c.typeAr : c.type}</div>
          <div class="heading-4 mb-2">${I18n.isRTL() ? c.studentAr : c.student}</div>
          <div class="caption mb-4">${c.id} · ${c.year}</div>
          ${ListHelper.statusBadge(c.status === 'issued' ? 'active' : 'pending')}
          <div class="mt-4 flex gap-2">
            <button class="btn btn--ghost btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button>
            <button class="btn btn--ghost btn--sm" data-i18n="common.download">${I18n.t('common.download')}</button>
          </div>
        </div>
      </div>`).join('');
  }
};

/* ——— المالية ——— */
const FinancePage = {
  init() {
    document.getElementById('fin-collected').textContent = FinanceData.fmt(48200000);
    document.getElementById('fin-pending').textContent = FinanceData.fmt(12800000);
    document.getElementById('fin-overdue').textContent = FinanceData.fmt(3400000);
    document.getElementById('fin-expenses').textContent = FinanceData.fmt(22630000);
    document.getElementById('fin-fees').innerHTML = FinanceData.fees.map(f => `<tr>
      <td>${f.student}</td><td>${I18n.isRTL() ? f.nameAr : f.name}</td>
      <td class="table__cell--numeric">${FinanceData.fmt(f.amount)}</td>
      <td class="table__cell--numeric">${FinanceData.fmt(f.paid)}</td>
      <td>${ListHelper.statusBadge(f.status)}</td>
    </tr>`).join('');
    document.getElementById('fin-inst').innerHTML = FinanceData.installments.map(i => `<tr>
      <td>${i.id}</td><td>${i.student}</td><td>${i.due}</td>
      <td class="table__cell--numeric">${FinanceData.fmt(i.amount)}</td>
      <td>${ListHelper.statusBadge(i.status)}</td>
    </tr>`).join('');
    document.getElementById('fin-pay').innerHTML = FinanceData.payments.map(p => `<tr>
      <td>${p.id}</td><td>${p.student}</td><td class="table__cell--numeric">${FinanceData.fmt(p.amount)}</td>
      <td>${p.method}</td><td>${p.date}</td><td>${p.ref}</td>
    </tr>`).join('');
    document.getElementById('fin-exp').innerHTML = FinanceData.expenses.map(e => `<tr>
      <td>${e.id}</td><td>${I18n.isRTL() ? e.categoryAr : e.category}</td>
      <td class="table__cell--numeric">${FinanceData.fmt(e.amount)}</td><td>${e.date}</td><td>${e.note}</td>
    </tr>`).join('');
  }
};

/* ——— العمليات ——— */
const AnnouncementsPage = {
  _q: '', _audience: '', _status: '',
  init() {
    document.getElementById('ann-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('ann-audience')?.addEventListener('change', e => { this._audience = e.target.value; this.render(); });
    document.getElementById('ann-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    document.getElementById('ann-add')?.addEventListener('click', () => Toast.success(I18n.t('common.save')));
    this.render();
  },
  render() {
    const items = OpsData.announcements.filter(a => {
      const q = !this._q || [a.title, a.titleAr].some(v => v.toLowerCase().includes(this._q));
      const aud = !this._audience || a.audience === this._audience;
      const s = !this._status || a.status === this._status;
      return q && aud && s;
    });
    
    // تحديث الإحصاءات
    document.getElementById('ann-total').textContent = OpsData.announcements.length;
    document.getElementById('ann-active').textContent = OpsData.announcements.filter(a => a.status === 'active').length;
    document.getElementById('ann-month').textContent = OpsData.announcements.filter(a => a.date.includes('2025-01')).length;
    document.getElementById('ann-scheduled').textContent = OpsData.announcements.filter(a => a.status === 'scheduled').length;
    const audienceLabels = { Parents: 'أولياء الأمور', Students: I18n.t('nav.students'), Teachers: I18n.t('nav.teachers'), All: I18n.t('common.all') };
    
    document.getElementById('ann-list').innerHTML = items.map(a => `
      <div class="card mb-4">
        <div class="card__header">
          <div><h3 class="card__title">${I18n.isRTL() ? a.titleAr : a.title}</h3>
          <p class="card__subtitle">${a.date} · ${audienceLabels[a.audience] || a.audience}</p></div>
          ${ListHelper.statusBadge(a.status)}
        </div>
        <div class="card__body">
          <p class="text-sm text-secondary">${I18n.isRTL() ? a.messageAr : a.message}</p>
        </div>
        <div class="card__footer flex gap-2">
          <button class="btn btn--ghost btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button>
          <button class="btn btn--ghost btn--sm text-danger" data-i18n="common.delete">${I18n.t('common.delete')}</button>
        </div>
      </div>`).join('');
  }
};

const MessagesPage = {
  init() {
    const list = document.getElementById('msg-list');
    const detail = document.getElementById('msg-detail');
    const renderDetail = (m) => {
      detail.innerHTML = `<div class="card"><div class="card__header"><h3 class="card__title">${I18n.isRTL() ? m.subjectAr : m.subject}</h3></div>
        <div class="card__body"><p class="text-sm text-secondary mb-4">${I18n.isRTL() ? m.fromAr : m.from} · ${m.time}</p>
        <p>${m.preview}</p>
        <div class="mt-6 flex gap-2"><button class="btn btn--primary btn--sm" data-i18n="messages.reply">${I18n.t('messages.reply')}</button>
        <button class="btn btn--secondary btn--sm" data-i18n="common.delete">${I18n.t('common.delete')}</button></div></div></div>`;
    };
    list.innerHTML = OpsData.messages.map((m, i) => `
      <button type="button" class="notification-item ${m.unread ? 'notification-item--unread' : ''}" data-idx="${i}" style="width:100%;border:none;background:transparent;text-align:start">
        <div class="notification-item__content">
          <div class="notification-item__title">${I18n.isRTL() ? m.fromAr : m.from}</div>
          <div class="notification-item__text">${I18n.isRTL() ? m.subjectAr : m.subject}</div>
          <div class="notification-item__time">${m.time}</div>
        </div>
      </button>`).join('');
    list.querySelectorAll('[data-idx]').forEach(btn => {
      btn.addEventListener('click', () => renderDetail(OpsData.messages[Number(btn.dataset.idx)]));
    });
    renderDetail(OpsData.messages[0]);
  }
};

const NotificationsPage = {
  init() {
    document.getElementById('notif-page-list').innerHTML = OpsData.notifications.map(n => `
      <div class="notif-widget-item">
        <span class="notif-widget-item__dot ${n.unread ? 'notif-widget-item__dot--unread' : 'notif-widget-item__dot--read'}"></span>
        <div class="flex-1"><div class="notif-widget-item__text font-medium">${I18n.isRTL() ? n.titleAr : n.title}</div>
        <div class="caption">${I18n.isRTL() ? n.textAr : n.text}</div></div>
        <span class="notif-widget-item__time">${n.time}</span>
      </div>`).join('');
  }
};

const LibraryPage = {
  _q: '', _status: '',
  init() {
    document.getElementById('lib-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('lib-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = OpsData.books.filter(b => {
      const q = !this._q || [b.title, b.titleAr, b.author].some(v => v.toLowerCase().includes(this._q));
      const s = !this._status || b.status === this._status;
      return q && s;
    });
    const empty = document.getElementById('lib-empty');
    const tbody = document.getElementById('lib-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('lib-total').textContent = OpsData.books.length;
    document.getElementById('lib-available').textContent = OpsData.books.filter(b => b.status === 'available').length;
    document.getElementById('lib-borrowed').textContent = OpsData.books.filter(b => b.status === 'borrowed').length;
    document.getElementById('lib-overdue').textContent = OpsData.books.filter(b => b.status === 'overdue').length;
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    tbody.innerHTML = items.map(b => `<tr>
      <td class="font-medium">${I18n.isRTL() ? b.titleAr : b.title}</td>
      <td>${b.author}</td><td>${b.available}/${b.copies}</td>
      <td>${ListHelper.statusBadge(b.status === 'available' ? 'active' : b.status === 'overdue' ? 'inactive' : 'pending')}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button></td>
    </tr>`).join('');
  }
};

const TransportPage = {
  _q: '', _status: '',
  init() {
    document.getElementById('tr-search')?.addEventListener('input', Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById('tr-status')?.addEventListener('change', e => { this._status = e.target.value; this.render(); });
    this.render();
  },
  render() {
    const items = OpsData.routes.filter(r => {
      const q = !this._q || [r.name, r.nameAr, r.bus, r.driver].some(v => v.toLowerCase().includes(this._q));
      const s = !this._status || r.status === this._status;
      return q && s;
    });
    const empty = document.getElementById('tr-empty');
    const tbody = document.getElementById('tr-tbody');
    
    // تحديث الإحصاءات
    document.getElementById('tr-total').textContent = OpsData.routes.length;
    document.getElementById('tr-active').textContent = OpsData.routes.filter(r => r.status === 'active').length;
    document.getElementById('tr-students').textContent = OpsData.routes.reduce((sum, r) => sum + r.students, 0);
    document.getElementById('tr-buses').textContent = OpsData.routes.length;
    
    if (!items.length) { tbody.innerHTML = ''; empty?.removeAttribute('hidden'); return; }
    empty?.setAttribute('hidden', '');
    tbody.innerHTML = items.map(r => `<tr>
      <td class="font-medium">${I18n.isRTL() ? r.nameAr : r.name}</td>
      <td>${r.bus}</td><td>${r.driver}</td><td>${r.students}</td>
      <td>${ListHelper.statusBadge(r.status)}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button></td>
    </tr>`).join('');
  }
};

const ReportsPage = {
  init() {
    Utils.$$('[data-report]').forEach(btn => {
      btn.addEventListener('click', () => Toast.success(I18n.t('reports.generating'), btn.getAttribute('data-report')));
    });
  }
};

/* ——— الذكاء الاصطناعي ——— */
const AICenterPage = {
  init() {
    const chat = document.getElementById('ai-chat-log');
    const input = document.getElementById('ai-chat-input');
    const send = () => {
      const text = input.value.trim();
      if (!text) return;
      chat.innerHTML += `<div class="activity-item"><div class="activity-item__avatar bg-primary-subtle text-primary">أنت</div>
        <div class="activity-item__content"><div class="activity-item__text">${Utils.escapeHtml(text)}</div></div></div>`;
      input.value = '';
      setTimeout(() => {
        chat.innerHTML += `<div class="activity-item"><div class="activity-item__avatar bg-info-subtle text-info">الذكاء</div>
          <div class="activity-item__content"><div class="activity-item__text">${I18n.t('ai.demoReply')}</div></div></div>`;
        chat.scrollTop = chat.scrollHeight;
      }, 500);
    };
    document.getElementById('ai-chat-send')?.addEventListener('click', send);
    input?.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
    document.getElementById('ai-exam-form')?.addEventListener('submit', e => {
      e.preventDefault();
      Toast.success(I18n.t('ai.examReady'));
    });
    document.getElementById('ai-report-form')?.addEventListener('submit', e => {
      e.preventDefault();
      Toast.success(I18n.t('ai.reportReady'));
    });
  }
};

/* ——— الإدارة ——— */
const UsersPage = {
  _page: 1,
  init() {
    this.render();
    document.getElementById('u-search')?.addEventListener('input', Utils.debounce(() => { this._page = 1; this.render(); }, 200));
  },
  render() {
    const q = (document.getElementById('u-search')?.value || '').toLowerCase();
    const items = AdminData.users.filter(u => !q || [u.name, u.nameAr, u.email, u.role].some(v => v.toLowerCase().includes(q)));
    const state = ListHelper.paginate(items, this._page, 8);
    const roleLabels = { Admin: 'مدير', Teacher: 'معلم', Accountant: 'محاسب', Registrar: 'مسؤول التسجيل', Viewer: 'مشاهد' };
    document.getElementById('u-tbody').innerHTML = state.slice.map(u => `<tr>
      <td><div class="table__avatar-cell"><div class="table__avatar">${Utils.getInitials(I18n.isRTL() ? u.nameAr : u.name)}</div>
      <div><div class="font-medium">${I18n.isRTL() ? u.nameAr : u.name}</div><div class="caption">${u.email}</div></div></div></td>
      <td>${roleLabels[u.role] || u.role}</td><td>${ListHelper.statusBadge(u.status)}</td>
      <td class="table__cell--actions"><button class="btn btn--ghost btn--sm" data-i18n="common.edit">${I18n.t('common.edit')}</button></td>
    </tr>`).join('');
    ListHelper.renderPagination(document.getElementById('u-pagination'), state, p => { this._page = p; this.render(); });
  }
};

const RolesPage = {
  init() {
    const head = document.getElementById('roles-head');
    const body = document.getElementById('roles-body');
    const roleLabels = { Admin: 'مدير', Teacher: 'معلم', Accountant: 'محاسب', Registrar: 'مسؤول التسجيل', Viewer: 'مشاهد' };
    const moduleLabels = {
      Students: I18n.t('nav.students'), Teachers: I18n.t('nav.teachers'), Academic: I18n.t('nav.academic'),
      Finance: I18n.t('nav.finance'), Library: I18n.t('nav.library'), Transport: I18n.t('nav.transport'),
      Reports: I18n.t('nav.reports'), AI: I18n.t('nav.ai'), Settings: I18n.t('nav.settings')
    };
    head.innerHTML = `<tr><th data-i18n="roles.module">${I18n.t('roles.module')}</th>${AdminData.roles.map(r => `<th>${roleLabels[r] || r}</th>`).join('')}</tr>`;
    body.innerHTML = AdminData.modules.map((mod, mi) => `<tr>
      <td class="font-medium">${moduleLabels[mod] || mod}</td>
      ${AdminData.roles.map(role => `<td class="text-center">${AdminData.permissions[role][mi] ? Icons.get('check', 'icon-sm') : '—'}</td>`).join('')}
    </tr>`).join('');
  }
};

const ActivityLogsPage = {
  init() {
    document.getElementById('logs-tbody').innerHTML = AdminData.logs.map(l => `<tr>
      <td class="caption" style="white-space:nowrap">${l.time}</td>
      <td>${l.user}</td>
      <td>${I18n.isRTL() ? l.actionAr : l.action}</td>
    </tr>`).join('');
  }
};

const SettingsPage = {
  init() {
    document.getElementById('settings-form')?.addEventListener('submit', e => {
      e.preventDefault();
      Toast.success(I18n.t('settings.saved'));
    });
  }
};

const BackupPage = {
  init() {
    document.getElementById('btn-backup')?.addEventListener('click', () => {
      Toast.success(I18n.t('backup.started'));
    });
    document.getElementById('btn-restore')?.addEventListener('click', () => {
      Toast.warning(I18n.t('backup.restoreConfirm'));
    });
  }
};

const AttendancePage = {
  _class: "7-A", _q: "",
  init() {
    document.getElementById("att-search")?.addEventListener("input", Utils.debounce(e => { this._q = e.target.value.toLowerCase(); this.render(); }, 200));
    document.getElementById("att-class")?.addEventListener("change", e => { this._class = e.target.value; this.render(); });
    document.getElementById("btn-save-attendance")?.addEventListener("click", () => {
      Toast.success(I18n.t("common.save"), "تم حفظ سجلات الحضور");
    });
    this.render();
  },
  render() {
    const tbody = document.getElementById("att-tbody");
    if (!tbody) return;
    const items = StudentsData.list.filter(s => {
      const classMatch = (s.grade + "-" + s.section) === this._class;
      const qMatch = !this._q || s.name.toLowerCase().includes(this._q) || (s.nameAr && s.nameAr.includes(this._q));
      return classMatch && qMatch;
    });

    let present = 0, absent = 0, late = 0, excused = 0;
    const attendanceLabels = {
      present: I18n.t('dashboard.present'),
      absent: I18n.t('dashboard.absent'),
      late: I18n.t('dashboard.late'),
      excused: I18n.t('attendance.excused')
    };

    tbody.innerHTML = items.map(s => {
      const statusId = Math.random();
      let status = "present";
      if (statusId > 0.95) { status = "excused"; excused++; }
      else if (statusId > 0.85) { status = "absent"; absent++; }
      else if (statusId > 0.75) { status = "late"; late++; }
      else { present++; }

      return `<tr>
        <td>
          <div class="table__avatar-cell">
            <div class="table__avatar">${Utils.getInitials(StudentsData.displayName(s))}</div>
            <div>
              <div class="font-medium">${Utils.escapeHtml(StudentsData.displayName(s))}</div>
              <div class="caption">${s.id}</div>
            </div>
          </div>
        </td>
        <td>${s.grade}-${Utils.sectionLabel(s.section)}</td>
        <td>
          <select class="form-select form-select--sm" style="width: 120px;">
            <option value="present" ${status==="present"?"selected":""}>${attendanceLabels.present}</option>
            <option value="absent" ${status==="absent"?"selected":""}>${attendanceLabels.absent}</option>
            <option value="late" ${status==="late"?"selected":""}>${attendanceLabels.late}</option>
            <option value="excused" ${status==="excused"?"selected":""}>${attendanceLabels.excused}</option>
          </select>
        </td>
        <td>
          <input type="text" class="form-input form-input--sm" placeholder="أضف ملاحظة..." value="${status==="excused"?"إجازة مرضية":""}" />
        </td>
      </tr>`;
    }).join("");

    if (items.length === 0) {
      tbody.innerHTML = `<tr><td colspan="4"><div class="empty-state"><div class="empty-state__title">لم يتم العثور على طلاب</div></div></td></tr>`;
    }

    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set("att-present", present);
    set("att-absent", absent);
    set("att-late", late);
    set("att-excused", excused);
  }
};

