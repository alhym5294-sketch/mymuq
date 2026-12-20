/* صفحة قائمة الطلاب — تقرأ من الخادم عند الاتصال وتحفظ عليه،
   وتعود إلى مخزن المتصفح فقط عند العمل بلا خادم (file://). */
const StudentsPage = {
  _rows: [],
  _count: 0,
  _page: 1,
  _perPage: 8,

  init() {
    this.bindFilters();
    this.load();
    this.loadStats();
  },

  filters() {
    const section = document.getElementById('filter-section')?.value || '';
    return this.compact({
      search: document.getElementById('student-search')?.value.trim() || '',
      grade: document.getElementById('filter-grade')?.value || '',
      status: document.getElementById('filter-status')?.value || '',
      section: section ? Utils.sectionLabel(section) : '',
    });
  },

  compact(values) {
    return Object.fromEntries(Object.entries(values).filter(([, v]) => v !== '' && v != null));
  },

  localFilter() {
    StudentsData.init();
    const { search, grade, status, section } = this.filters();
    const q = (search || '').toLowerCase();
    return StudentsData.list.filter(s => {
      const matchQ = !q || [s.name, s.nameAr, s.id, s.parent].some(v => (v || '').toLowerCase().includes(q));
      return matchQ && (!grade || s.grade === grade) && (!status || s.status === status)
        && (!section || s.section === section || Utils.sectionLabel(s.section) === section);
    });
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
      const page = await Api.get('/api/students/',
        this.compact({ page: this._page, page_size: this._perPage, ...this.filters() }));
      this._rows = (page.results || []).map(row => StudentsApi.toView(row));
      this._count = page.count || 0;
    } catch (error) {
      this._rows = [];
      this._count = 0;
      Toast.error(I18n.t('common.requestFailed'));
    }
    this.renderTable();
  },

  async loadStats() {
    if (!Api.ONLINE) return;
    const monthStart = `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, '0')}-01`;
    const one = { page_size: 1 };
    try {
      const [total, active, withdrawn, joined] = await Promise.all([
        this.count(one),
        this.count({ ...one, status: 'active' }),
        this.count({ ...one, status: 'withdrawn' }),
        this.count({ ...one, joined_after: monthStart }),
      ]);
      const set = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      set('stat-total', total);
      set('stat-active', active);
      set('stat-withdrawn', withdrawn);
      set('stat-new', joined);
    } catch (error) {
      /* الأرقام تبقى فارغة بدل أن توهم بقيمة حقيقية */
    }
  },

  async count(params) {
    const data = await Api.get('/api/students/', params);
    return data.count || 0;
  },

  refresh() {
    this._page = 1;
    this.load();
  },

  renderStats() {
    if (Api.ONLINE) return;
    const all = StudentsData.list;
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-total', all.length);
    set('stat-active', all.filter(s => s.status === 'active').length);
    set('stat-new', all.filter(s => (s.enrolled || '').startsWith('2024-09') || (s.enrolled || '').startsWith('2025')).length);
    set('stat-withdrawn', all.filter(s => s.status === 'withdrawn').length);
  },

  bindFilters() {
    const search = document.getElementById('student-search');
    const grade = document.getElementById('filter-grade');
    const status = document.getElementById('filter-status');
    const section = document.getElementById('filter-section');

    const apply = Utils.debounce(() => this.refresh(), 250);
    [search, grade, status, section].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-add-student')?.addEventListener('click', () => {
      EntityForms.openStudent(() => this.afterSave(), null);
    });

    document.getElementById('btn-export-students')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  afterSave() {
    this.refresh();
    this.loadStats();
  },

  _statusKey(status) {
    return status === 'active' ? 'common.active' : status === 'pending' ? 'common.pending' : 'students.withdrawn';
  },

  async allRows() {
    if (!Api.ONLINE) return this.localFilter();
    const collected = [];
    let page = 1;
    for (; page <= 25; page++) {
      const data = await Api.get('/api/students/',
        this.compact({ page, page_size: 100, ...this.filters() }));
      collected.push(...(data.results || []).map(row => StudentsApi.toView(row)));
      if (!data.next || collected.length >= (data.count || 0)) break;
    }
    return collected;
  },

  async exportCsv() {
    let rows;
    try {
      rows = await this.allRows();
    } catch (error) {
      Toast.error(I18n.t('common.requestFailed'));
      return;
    }
    const table = [['المعرف', 'الاسم', 'الصف', 'الشعبة', 'ولي الأمر', 'الهاتف', 'الحالة']];
    rows.forEach(s => {
      table.push([s.id, s.nameAr, s.grade, Utils.sectionLabel(s.section), s.parent, s.phone, I18n.t(this._statusKey(s.status))]);
    });
    const csv = table.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `الطلاب_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  renderTable() {
    const tbody = document.getElementById('students-tbody');
    const empty = document.getElementById('students-empty');
    const pagination = document.getElementById('students-pagination');
    if (!tbody) return;

    const total = Api.ONLINE ? this._count : this._rows.length;
    const start = (this._page - 1) * this._perPage;
    const pageItems = Api.ONLINE ? this._rows : this._rows.slice(start, start + this._perPage);

    if (!total) {
      tbody.innerHTML = '';
      empty?.removeAttribute('hidden');
      if (pagination) pagination.innerHTML = '';
      return;
    }
    empty?.setAttribute('hidden', '');

    tbody.innerHTML = pageItems.map(s => {
      const statusClass = s.status === 'active' ? 'active' : s.status === 'pending' ? 'pending' : 'inactive';
      const statusKey = this._statusKey(s.status);
      return `
        <tr>
          <td>
            <div class="table__avatar-cell">
              <div class="table__avatar">${Utils.escapeHtml(Utils.getInitials(StudentsData.displayName(s)))}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(StudentsData.displayName(s))}</div>
                <div class="caption">${Utils.escapeHtml(s.id)}</div>
              </div>
            </div>
          </td>
          <td>${Utils.escapeHtml(s.grade || '—')}-${Utils.escapeHtml(Utils.sectionLabel(s.section) || '—')}</td>
          <td>${Utils.escapeHtml(s.parent || '—')}</td>
          <td dir="ltr">${Utils.escapeHtml(s.phone || '—')}</td>
          <td><span class="table__status table__status--${statusClass}">${I18n.t(statusKey)}</span></td>
          <td>${Utils.escapeHtml(s.enrolled || '—')}</td>
          <td class="table__cell--actions">
            <div class="btn-group">
              <a href="${Utils.safeUrl('student-profile.html?id=' + encodeURIComponent(s.id))}" class="btn btn--ghost btn--sm">${I18n.t('common.view')}</a>
              <button type="button" class="btn btn--ghost btn--sm" data-edit="${Utils.escapeHtml(s.id)}">${I18n.t('common.edit')}</button>
            </div>
          </td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-edit');
        const student = this._rows.find(s => s.id === key) || this._rows[0];
        EntityForms.openStudent(() => this.afterSave(), student);
      });
    });

    if (typeof ListHelper !== 'undefined') {
      const state = Api.ONLINE
        ? { page: this._page, pages: Math.max(1, Math.ceil(total / this._perPage)), total,
            start, end: Math.min(start + this._perPage, total) }
        : ListHelper.paginate(this._rows, this._page, this._perPage);
      this._page = state.page;
      ListHelper.renderPagination(pagination, state, p => {
        if (Api.ONLINE) { this._page = p; this.load(); }
        else { this._page = p; this.renderTable(); }
      });
    } else {
      this.renderPagination(total, pagination);
    }
  },

  renderPagination(total, el) {
    if (!el) return;
    const pages = Math.ceil(total / this._perPage) || 1;
    const from = total ? (this._page - 1) * this._perPage + 1 : 0;
    const to = Math.min(this._page * this._perPage, total);
    let buttons = '';
    for (let i = 1; i <= pages; i++) {
      buttons += `<button class="pagination__btn ${i === this._page ? 'pagination__btn--active' : ''}" data-page="${i}">${i}</button>`;
    }
    el.innerHTML = `<div class="pagination">
      <div class="pagination__info">${I18n.t('common.showing')} ${from}–${to} ${I18n.t('common.of')} ${total}</div>
      <div class="pagination__nav">
        <button class="pagination__btn" data-page="prev" ${this._page <= 1 ? 'disabled' : ''}>${Icons.get('chevron-left', 'icon-sm')}</button>
        ${buttons}
        <button class="pagination__btn" data-page="next" ${this._page >= pages ? 'disabled' : ''}>${Icons.get('chevron-right', 'icon-sm')}</button>
      </div></div>`;
    el.querySelectorAll('[data-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        const p = btn.getAttribute('data-page');
        if (p === 'prev') this._page = Math.max(1, this._page - 1);
        else if (p === 'next') this._page = Math.min(pages, this._page + 1);
        else this._page = Number(p);
        this.renderTable();
      });
    });
  }
};
