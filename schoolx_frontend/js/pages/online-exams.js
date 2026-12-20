/* منطق صفحة الامتحانات الإلكترونية */
const OnlineExams = {
  _initialized: false,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.bindEvents();
    this.renderStats();
    this.renderExams();
  },

  bindEvents() {
    // زر إنشاء الامتحان
    document.getElementById('btn-create-exam')?.addEventListener('click', () => {
      this.showCreateExamModal();
    });

    // البحث
    document.getElementById('exam-search')?.addEventListener('input', (e) => {
      this.renderExams(e.target.value);
    });

    // المرشحات
    document.getElementById('filter-subject')?.addEventListener('change', () => {
      this.renderExams();
    });

    document.getElementById('filter-status')?.addEventListener('change', () => {
      this.renderExams();
    });

    // التصدير
    document.getElementById('btn-export')?.addEventListener('click', () => {
      this.exportData();
    });
  },

  renderStats() {
    const stats = ExamsData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-active').textContent = stats.active;
    document.getElementById('stat-scheduled').textContent = stats.scheduled;
    document.getElementById('stat-completed').textContent = stats.completed;
  },

  renderExams(searchQuery = '') {
    const tbody = document.getElementById('exams-tbody');
    const emptyState = document.getElementById('exams-empty');
    const search = document.getElementById('exam-search')?.value || searchQuery;
    const subjectFilter = document.getElementById('filter-subject')?.value || '';
    const statusFilter = document.getElementById('filter-status')?.value || '';

    let exams = ExamsData.getExams();

    // تطبيق البحث
    if (search) {
      exams = ExamsData.searchExams(search);
    }

    // تطبيق المرشحات
    if (subjectFilter) {
      exams = exams.filter(e => e.subject === subjectFilter);
    }

    if (statusFilter) {
      exams = exams.filter(e => e.status === statusFilter);
    }

    if (exams.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = exams.map(exam => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(exam.name)}</div>
          <div style="font-size: 0.875rem; color: var(--color-text-muted);">${Utils.escapeHtml(exam.id)}</div>
        </td>
        <td>${Utils.escapeHtml(this.getSubjectLabel(exam.subject))}</td>
        <td>${I18n.t('onlineExams.grade')} ${Utils.escapeHtml(exam.grade)}</td>
        <td>${Utils.escapeHtml(exam.duration)} دقيقة</td>
        <td>${Utils.escapeHtml(exam.totalMarks)}</td>
        <td>${Utils.escapeHtml(exam.questions.length)}</td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(exam.status))}">
            ${Utils.escapeHtml(this.getStatusLabel(exam.status))}
          </span>
        </td>
        <td>
          <div style="display: flex; gap: 0.5rem;">
            <button class="btn btn--link btn--sm" onclick="OnlineExams.viewExam(${Utils.jsArg(exam.id)})" data-i18n="common.view"></button>
            <button class="btn btn--link btn--sm" onclick="OnlineExams.editExam(${Utils.jsArg(exam.id)})" data-i18n="common.edit"></button>
            <button class="btn btn--link btn--sm" onclick="OnlineExams.takeExam(${Utils.jsArg(exam.id)})" data-i18n="onlineExams.takeExam"></button>
            <button class="btn btn--link btn--sm" onclick="OnlineExams.deleteExam(${Utils.jsArg(exam.id)})" data-i18n="common.delete"></button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  getStatusBadgeClass(status) {
    const classes = {
      active: 'success',
      scheduled: 'info',
      completed: 'warning'
    };
    return classes[status] || 'default';
  },

  getStatusLabel(status) {
    const labels = {
      active: I18n.t('onlineExams.active'),
      scheduled: I18n.t('onlineExams.scheduled'),
      completed: I18n.t('onlineExams.completed'),
      draft: 'مسودة'
    };
    return labels[status] || status;
  },

  getSubjectLabel(subject) {
    const labels = {
      math: I18n.t('subjects.math'),
      mathematics: I18n.t('subjects.mathematics'),
      science: I18n.t('subjects.science'),
      english: I18n.t('subjects.english'),
      arabic: I18n.t('subjects.arabic'),
      islamic: I18n.t('subjects.islamic'),
      social: I18n.t('subjects.social'),
      physics: I18n.t('subjects.physics'),
      biology: I18n.t('subjects.biology'),
      chemistry: I18n.t('subjects.chemistry')
    };
    return labels[subject] || subject;
  },

  showCreateExamModal() {
    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="onlineExams.createExam">${I18n.t('onlineExams.createExam')}</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="exam-form">
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.examName">${I18n.t('onlineExams.examName')}</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.subject">${I18n.t('onlineExams.subject')}</label>
            <select name="subject" class="form-select" required>
              <option value="math">${I18n.t('subjects.math')}</option>
              <option value="science">${I18n.t('subjects.science')}</option>
              <option value="english">${I18n.t('subjects.english')}</option>
              <option value="arabic">${I18n.t('subjects.arabic')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.grade">${I18n.t('onlineExams.grade')}</label>
            <select name="grade" class="form-select" required>
              ${[1,2,3,4,5,6,7,8,9,10,11,12].map(g => `<option value="${g}">${g}</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.duration">${I18n.t('onlineExams.duration')}</label>
            <input type="number" name="duration" class="form-input" value="60" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.totalMarks">${I18n.t('onlineExams.totalMarks')}</label>
            <input type="number" name="totalMarks" class="form-input" value="100" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.passingMarks">${I18n.t('onlineExams.passingMarks')}</label>
            <input type="number" name="passingMarks" class="form-input" value="60" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.startDate">${I18n.t('onlineExams.startDate')}</label>
            <input type="date" name="startDate" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.endDate">${I18n.t('onlineExams.endDate')}</label>
            <input type="date" name="endDate" class="form-input" required />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" id="btn-save-exam" data-i18n="common.save">${I18n.t('common.save')}</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-save-exam')?.addEventListener('click', () => {
      const form = document.getElementById('exam-form');
      const formData = new FormData(form);

      const exam = {
        name: formData.get('name'),
        subject: formData.get('subject'),
        grade: formData.get('grade'),
        duration: parseInt(formData.get('duration')),
        totalMarks: parseInt(formData.get('totalMarks')),
        passingMarks: parseInt(formData.get('passingMarks')),
        startDate: formData.get('startDate'),
        endDate: formData.get('endDate'),
        questions: [],
        instructions: [
          I18n.t('onlineExams.instruction1'),
          I18n.t('onlineExams.instruction2'),
          I18n.t('onlineExams.instruction3')
        ],
        settings: {
          autoGrade: true,
          randomize: false,
          showResults: true,
          allowRetake: false,
          maxAttempts: 1
        }
      };

      ExamsData.addExam(exam);
      Modal.close();
      this.renderStats();
      this.renderExams();
      Toast.show(I18n.t('onlineExams.createSuccess'), 'success');
    });
  },

  viewExam(id) {
    const exam = ExamsData.getExamById(id);
    if (!exam) return;

    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(exam.name)}</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
          <div><label class="form-label">${I18n.t('onlineExams.subject')}</label><div>${Utils.escapeHtml(this.getSubjectLabel(exam.subject))}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.grade')}</label><div>${Utils.escapeHtml(exam.grade)}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.duration')}</label><div>${Utils.escapeHtml(exam.duration)} دقيقة</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.totalMarks')}</label><div>${Utils.escapeHtml(exam.totalMarks)}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.passingMarks')}</label><div>${Utils.escapeHtml(exam.passingMarks)}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.questions')}</label><div>${Utils.escapeHtml(exam.questions.length)}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.status')}</label><div>${Utils.escapeHtml(this.getStatusLabel(exam.status))}</div></div>
          <div><label class="form-label">${I18n.t('onlineExams.startDate')}</label><div>${Utils.escapeHtml(exam.startDate)}</div></div>
        </div>
        <div style="margin-top: 1rem;">
          <label class="form-label">${I18n.t('onlineExams.instructions')}</label>
          <ul>${exam.instructions.map(i => `<li>${Utils.escapeHtml(i)}</li>`).join('')}</ul>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.close">${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHTML);
  },

  editExam(id) {
    const exam = ExamsData.getExamById(id);
    if (!exam) return;

    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="onlineExams.edit">${I18n.t('onlineExams.edit')}</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="exam-form">
          <div class="form-group">
            <label class="form-label" data-i18n="onlineExams.status">${I18n.t('onlineExams.status')}</label>
            <select name="status" class="form-select">
              <option value="scheduled" ${exam.status === 'scheduled' ? 'selected' : ''}>${I18n.t('onlineExams.scheduled')}</option>
              <option value="active" ${exam.status === 'active' ? 'selected' : ''}>${I18n.t('onlineExams.active')}</option>
              <option value="completed" ${exam.status === 'completed' ? 'selected' : ''}>${I18n.t('onlineExams.completed')}</option>
            </select>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" id="btn-update-exam" data-i18n="common.save">${I18n.t('common.save')}</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-update-exam')?.addEventListener('click', () => {
      const form = document.getElementById('exam-form');
      const formData = new FormData(form);

      const updates = {
        status: formData.get('status')
      };

      ExamsData.updateExam(id, updates);
      Modal.close();
      this.renderStats();
      this.renderExams();
      Toast.show(I18n.t('onlineExams.updateSuccess'), 'success');
    });
  },

  deleteExam(id) {
    if (!confirm(I18n.t('common.confirm'))) return;

    ExamsData.deleteExam(id);
    this.renderStats();
    this.renderExams();
    Toast.show(I18n.t('onlineExams.deleteSuccess'), 'success');
  },

  takeExam(id) {
    const exam = ExamsData.getExamById(id);
    if (!exam) return;

    if (exam.status !== 'active') {
      Toast.show('الاختبار غير نشط', 'error');
      return;
    }

    // حفظ معرّف الامتحان لصفحة الأداء
    Utils.storage.set('current_exam_id', id);
    Router.navigate('take-exam.html');
  },

  exportData() {
    const exams = ExamsData.getExams();
    const csv = [
      ['المعرف', 'الاسم', 'المادة', 'الصف', 'المدة (دقائق)', 'الدرجة الكاملة', 'درجة النجاح', 'عدد الأسئلة', 'الحالة', 'تاريخ البدء', 'تاريخ الانتهاء'].join(','),
      ...exams.map(e => [e.id, e.name, this.getSubjectLabel(e.subject), e.grade, e.duration, e.totalMarks, e.passingMarks, e.questions.length, this.getStatusLabel(e.status), e.startDate, e.endDate].map(c => Utils.csvCell(c)).join(','))
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'تصدير-الامتحانات.csv';
    a.click();
    URL.revokeObjectURL(url);

    Toast.show(I18n.t('common.export') + ' - ' + I18n.t('common.success'), 'success');
  }
};

// التهيئة عند جاهزية هيكل الصفحة
document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('exams-tbody')) {
    await I18n.init();
    OnlineExams.init();
    I18n.apply();
  }
});
