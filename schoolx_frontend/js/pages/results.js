/* صفحة النتائج — درجات الطلاب والأداء الدراسي */
const ResultsPage = {
  _filtered: [],
  _page: 1,
  _perPage: 10,

  init() {
    ResultsData.init();
    StudentsData.init();
    this._filtered = [...ResultsData.list];
    this.renderStats();
    this.renderTable();
    this.bindFilters();
  },

  refresh() {
    ResultsData.init();
    this._page = 1;
    const search = document.getElementById('results-search');
    const grade = document.getElementById('filter-grade');
    const subject = document.getElementById('filter-subject');
    const term = document.getElementById('filter-term');
    const q = (search?.value || '').toLowerCase().trim();
    this._filtered = ResultsData.list.filter(item => {
      const matchQ = !q || [item.studentName, item.studentId, item.teacher].some(v => (v || '').toLowerCase().includes(q));
      const matchGrade = !grade?.value || item.grade === grade.value;
      const matchSubject = !subject?.value || item.subject === subject.value;
      const matchTerm = !term?.value || item.term === term.value;
      return matchQ && matchGrade && matchSubject && matchTerm;
    });
    this.renderStats();
    this.renderTable();
  },

  renderStats() {
    const stats = ResultsData.getStats();
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-students', stats.totalStudents);
    set('stat-average', stats.averageScore + '%');
    set('stat-pass', stats.passRate + '%');
    set('stat-highest', stats.highestScore + '%');
  },

  bindFilters() {
    const search = document.getElementById('results-search');
    const grade = document.getElementById('filter-grade');
    const subject = document.getElementById('filter-subject');
    const term = document.getElementById('filter-term');

    const apply = Utils.debounce(() => this.refresh(), 200);
    [search, grade, subject, term].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-add-grade')?.addEventListener('click', () => {
      this.openGradeModal();
    });

    document.getElementById('btn-export-results')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  openGradeModal(result = null) {
    const isEdit = !!result;
    const students = StudentsData.list;
    Modal.open({
      title: isEdit ? I18n.t('results.editGrade') : I18n.t('results.addGrade'),
      content: `
        <form id="grade-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="grade-student" data-i18n="results.selectStudent">${I18n.t('results.selectStudent')}</label>
            <select id="grade-student" name="studentId" class="form-select" required>
              <option value="">${I18n.t('results.selectStudent')}</option>
              ${students.map(s => `<option value="${Utils.escapeHtml(s.id)}" ${result?.studentId === s.id ? 'selected' : ''}>${Utils.escapeHtml(s.name)} (${Utils.escapeHtml(s.id)})</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="grade-subject" data-i18n="results.subject">${I18n.t('results.subject')}</label>
            <select id="grade-subject" name="subject" class="form-select" required>
              <option value="mathematics" ${result?.subject === 'mathematics' ? 'selected' : ''} data-i18n="subjects.math">${I18n.t('subjects.math')}</option>
              <option value="arabic" ${result?.subject === 'arabic' ? 'selected' : ''} data-i18n="subjects.arabic">${I18n.t('subjects.arabic')}</option>
              <option value="english" ${result?.subject === 'english' ? 'selected' : ''} data-i18n="subjects.english">${I18n.t('subjects.english')}</option>
              <option value="science" ${result?.subject === 'science' ? 'selected' : ''} data-i18n="subjects.science">${I18n.t('subjects.science')}</option>
              <option value="islamic" ${result?.subject === 'islamic' ? 'selected' : ''} data-i18n="subjects.islamic">${I18n.t('subjects.islamic')}</option>
              <option value="social" ${result?.subject === 'social' ? 'selected' : ''} data-i18n="subjects.social">${I18n.t('subjects.social')}</option>
              <option value="physics" ${result?.subject === 'physics' ? 'selected' : ''} data-i18n="subjects.physics">${I18n.t('subjects.physics')}</option>
              <option value="chemistry" ${result?.subject === 'chemistry' ? 'selected' : ''} data-i18n="subjects.chemistry">${I18n.t('subjects.chemistry')}</option>
              <option value="biology" ${result?.subject === 'biology' ? 'selected' : ''} data-i18n="subjects.biology">${I18n.t('subjects.biology')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="grade-term" data-i18n="results.term">${I18n.t('results.term')}</label>
            <select id="grade-term" name="term" class="form-select" required>
              <option value="midterm" ${result?.term === 'midterm' ? 'selected' : ''} data-i18n="results.midterm">${I18n.t('results.midterm')}</option>
              <option value="final" ${result?.term === 'final' ? 'selected' : ''} data-i18n="results.final">${I18n.t('results.final')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="grade-score" data-i18n="results.score">${I18n.t('results.score')}</label>
            <input type="number" id="grade-score" name="score" class="form-input" value="${Utils.escapeHtml(result?.score || 0)}" min="0" max="100" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="grade-teacher" data-i18n="results.teacher">${I18n.t('results.teacher')}</label>
            <input type="text" id="grade-teacher" name="teacher" class="form-input" value="${Utils.escapeHtml(result?.teacher || '')}" />
          </div>
          <div class="form-group">
            <label class="form-label" for="grade-date" data-i18n="results.examDate">${I18n.t('results.examDate')}</label>
            <input type="date" id="grade-date" name="examDate" class="form-input" value="${Utils.escapeHtml(result?.examDate || '')}" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: isEdit ? I18n.t('common.save') : I18n.t('common.add'), type: 'primary', action: () => this.saveGrade(result?.id) }
      ]
    });
  },

  saveGrade(id) {
    const studentId = document.getElementById('grade-student').value;
    const subject = document.getElementById('grade-subject').value;
    const term = document.getElementById('grade-term').value;
    const score = parseInt(document.getElementById('grade-score').value) || 0;
    const teacher = document.getElementById('grade-teacher').value.trim();
    const examDate = document.getElementById('grade-date').value;

    if (!studentId || !subject || !term) {
      Toast.error(I18n.t('results.requiredFields'));
      return;
    }

    const student = StudentsData.getById(studentId);
    const letterGrade = ResultsData.getLetterGrade(score);
    const status = ResultsData.getStatus(score);

    const data = {
      studentId,
      studentName: student?.name || 'غير معروف',
      grade: student?.grade || '—',
      section: student?.section || '—',
      subject,
      term,
      score,
      letterGrade,
      status,
      teacher,
      examDate
    };

    if (id) {
      ResultsData.update(id, data);
      Toast.success(I18n.t('results.updateSuccess'));
    } else {
      ResultsData.add(data);
      Toast.success(I18n.t('results.addSuccess'));
    }

    Modal.close();
    this.refresh();
  },

  exportCsv() {
    const rows = [['المعرف', 'اسم الطالب', 'رقم الطالب', 'الصف', 'الشعبة', 'المادة', 'الفصل', 'الدرجة', 'التقدير', 'الحالة', 'المعلم', 'تاريخ الامتحان']];
    ResultsData.list.forEach(item => {
      const statusLabel = item.status === 'pass' ? I18n.t('results.pass') : I18n.t('results.fail');
      const termLabel = item.term === 'midterm' ? I18n.t('results.midterm') : I18n.t('results.final');
      rows.push([item.id, item.studentName, item.studentId, item.grade, Utils.sectionLabel(item.section), this._getSubjectLabel(item.subject), termLabel, item.score, item.letterGrade, statusLabel, item.teacher, item.examDate]);
    });
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `النتائج_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  renderTable() {
    const tbody = document.getElementById('results-tbody');
    const empty = document.getElementById('results-empty');
    const pagination = document.getElementById('results-pagination');
    if (!tbody) return;

    const total = this._filtered.length;
    const start = (this._page - 1) * this._perPage;
    const pageItems = this._filtered.slice(start, start + this._perPage);

    if (!total) {
      tbody.innerHTML = '';
      empty?.removeAttribute('hidden');
      if (pagination) pagination.innerHTML = '';
      return;
    }
    empty?.setAttribute('hidden', '');

    tbody.innerHTML = pageItems.map(item => {
      const subjectLabel = this._getSubjectLabel(item.subject);
      const termLabel = item.term === 'midterm' ? I18n.t('results.midterm') : I18n.t('results.final');
      const statusClass = item.status === 'pass' ? 'active' : 'inactive';
      const statusLabel = item.status === 'pass' ? I18n.t('results.pass') : I18n.t('results.fail');
      const gradeColor = this._getGradeColor(item.letterGrade);
      return `
        <tr>
          <td>
            <div class="table__avatar-cell">
              <div class="table__avatar">${Utils.escapeHtml(Utils.getInitials(item.studentName))}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(item.studentName)}</div>
                <div class="caption">${Utils.escapeHtml(item.studentId)}</div>
              </div>
            </div>
          </td>
          <td>${Utils.escapeHtml(item.grade)}-${Utils.escapeHtml(Utils.sectionLabel(item.section))}</td>
          <td><span class="table__badge">${Utils.escapeHtml(subjectLabel)}</span></td>
          <td>${termLabel}</td>
          <td><span class="result-score" style="color: ${Utils.escapeHtml(gradeColor)}">${Utils.escapeHtml(item.score)}%</span></td>
          <td><span class="result-grade" style="background: ${Utils.escapeHtml(gradeColor)}20; color: ${Utils.escapeHtml(gradeColor)}">${Utils.escapeHtml(item.letterGrade)}</span></td>
          <td><span class="table__status table__status--${statusClass}">${statusLabel}</span></td>
          <td class="table__cell--actions">
            <div class="btn-group">
              <button type="button" class="btn btn--ghost btn--sm" data-view="${Utils.escapeHtml(item.id)}">${I18n.t('common.view')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-edit="${Utils.escapeHtml(item.id)}">${I18n.t('common.edit')}</button>
              <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete="${Utils.escapeHtml(item.id)}">${I18n.t('common.delete')}</button>
            </div>
          </td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-view]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ResultsData.getById(btn.getAttribute('data-view'));
        this.viewResult(item);
      });
    });

    tbody.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ResultsData.getById(btn.getAttribute('data-edit'));
        this.openGradeModal(item);
      });
    });

    tbody.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-delete');
        if (confirm(I18n.t('results.deleteConfirm'))) {
          ResultsData.delete(id);
          Toast.success(I18n.t('results.deleteSuccess'));
          this.refresh();
        }
      });
    });

    this.renderPagination(total, pagination);
  },

  _getSubjectLabel(subject) {
    const labels = {
      mathematics: I18n.t('subjects.math'),
      arabic: I18n.t('subjects.arabic'),
      english: I18n.t('subjects.english'),
      science: I18n.t('subjects.science'),
      islamic: I18n.t('subjects.islamic'),
      social: I18n.t('subjects.social'),
      physics: I18n.t('subjects.physics'),
      biology: I18n.t('subjects.biology'),
      chemistry: I18n.t('subjects.chemistry')
    };
    return labels[subject] || subject;
  },

  _getGradeColor(letterGrade) {
    if (letterGrade.startsWith('A')) return 'var(--color-success)';
    if (letterGrade.startsWith('B')) return 'var(--color-info)';
    if (letterGrade.startsWith('C')) return 'var(--color-warning)';
    if (letterGrade.startsWith('D')) return 'var(--color-primary)';
    return 'var(--color-danger)';
  },

  viewResult(item) {
    if (!item) return;
    const subjectLabel = this._getSubjectLabel(item.subject);
    const termLabel = item.term === 'midterm' ? I18n.t('results.midterm') : I18n.t('results.final');
    const statusLabel = item.status === 'pass' ? I18n.t('results.pass') : I18n.t('results.fail');
    Modal.open({
      title: `${I18n.t('results.studentResult')} - ${Utils.escapeHtml(item.studentName)}`,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.studentId">${I18n.t('results.studentId')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.studentId)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.grade">${I18n.t('results.grade')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.grade)}-${Utils.escapeHtml(Utils.sectionLabel(item.section))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.subject">${I18n.t('results.subject')}</span>
            <span class="detail-value">${Utils.escapeHtml(subjectLabel)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.term">${I18n.t('results.term')}</span>
            <span class="detail-value">${termLabel}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.score">${I18n.t('results.score')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.score)}%</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.letterGrade">${I18n.t('results.letterGrade')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.letterGrade)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.status">${I18n.t('results.status')}</span>
            <span class="detail-value">${statusLabel}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.teacher">${I18n.t('results.teacher')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.teacher || '—')}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="results.examDate">${I18n.t('results.examDate')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.examDate || '—')}</span>
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });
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
