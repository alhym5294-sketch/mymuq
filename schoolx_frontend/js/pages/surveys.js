/* صفحة الاستبيانات والتقييمات */

const SurveysPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadSurveys();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-create-survey')?.addEventListener('click', () => this.showCreateSurveyModal());
    document.getElementById('btn-survey-report')?.addEventListener('click', () => this.generateReport());

    document.getElementById('survey-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadSurveys(e.target.value);
    });

    document.getElementById('filter-survey-type')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadSurveys();
    });

    document.getElementById('filter-survey-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadSurveys();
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

        if (tabId === 'student-surveys') {
          this.loadSurveysByType('student', 'student-surveys-grid');
        } else if (tabId === 'teacher-surveys') {
          this.loadSurveysByType('teacher', 'teacher-surveys-grid');
        } else if (tabId === 'parent-surveys') {
          this.loadSurveysByType('parent', 'parent-surveys-grid');
        }
      });
    });
  },

  loadStats() {
    const stats = SurveysData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-active').textContent = stats.active;
    document.getElementById('stat-responses').textContent = stats.responses;
    document.getElementById('stat-completion').textContent = stats.completion + '%';
  },

  loadSurveys(search = '') {
    let surveys = SurveysData.getSurveys();

    const typeFilter = document.getElementById('filter-survey-type')?.value;
    const statusFilter = document.getElementById('filter-survey-status')?.value;

    if (typeFilter) {
      surveys = surveys.filter(s => s.type === typeFilter);
    }
    if (statusFilter) {
      surveys = surveys.filter(s => s.status === statusFilter);
    }
    if (search) {
      surveys = surveys.filter(s =>
        s.title.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderSurveys(surveys);
  },

  renderSurveys(surveys) {
    const tbody = document.getElementById('surveys-tbody');
    const emptyState = document.getElementById('surveys-empty');

    if (surveys.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = surveys.map(survey => {
      const completionRate = survey.totalRecipients > 0
        ? Math.round((survey.responses / survey.totalRecipients) * 100)
        : 0;

      return `
        <tr>
          <td>
            <div class="table-cell-primary">${Utils.escapeHtml(survey.title)}</div>
          </td>
          <td><span class="badge badge--${this.getTypeBadgeClass(survey.type)}">${Utils.escapeHtml(this.getTypeLabel(survey.type))}</span></td>
          <td>${survey.responses} / ${survey.totalRecipients}</td>
          <td>
            <div class="progress-bar" style="width: 100px; height: 8px; background: var(--color-bg-subtle); border-radius: 4px; overflow: hidden;">
              <div style="width: ${completionRate}%; height: 100%; background: var(--color-primary);"></div>
            </div>
            <span class="text-muted" style="font-size: 0.75rem;">${completionRate}%</span>
          </td>
          <td>${Utils.escapeHtml(Utils.formatDate(survey.createdDate))}</td>
          <td><span class="badge badge--${this.getStatusBadgeClass(survey.status)}">${Utils.escapeHtml(this.getStatusLabel(survey.status))}</span></td>
          <td>
            <div class="table-actions">
              <button class="btn btn--icon btn--sm" onclick="SurveysPage.viewSurvey(${survey.id})" title="${I18n.t('common.view')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              </button>
              <button class="btn btn--icon btn--sm" onclick="SurveysPage.editSurvey(${survey.id})" title="${I18n.t('common.edit')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
              </button>
              <button class="btn btn--icon btn--sm" onclick="SurveysPage.deleteSurvey(${survey.id})" title="${I18n.t('common.delete')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  },

  loadSurveysByType(type, containerId) {
    const surveys = SurveysData.getSurveysByType(type);
    const container = document.getElementById(containerId);

    if (surveys.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__icon"><svg class="icon-lg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg></div>
          <div class="empty-state__title">لا توجد استبيانات</div>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="survey-grid">
        ${surveys.map(survey => `
          <div class="survey-card">
            <div class="survey-card__header">
              <h3 class="survey-card__title">${Utils.escapeHtml(survey.title)}</h3>
              <span class="badge badge--${this.getStatusBadgeClass(survey.status)}">${Utils.escapeHtml(this.getStatusLabel(survey.status))}</span>
            </div>
            <div class="survey-card__stats">
              <div class="survey-card__stat">
                <span class="survey-card__stat-label">${I18n.t('surveys.responses')}</span>
                <span class="survey-card__stat-value">${survey.responses}</span>
              </div>
              <div class="survey-card__stat">
                <span class="survey-card__stat-label">التقييم</span>
                <span class="survey-card__stat-value">${survey.averageRating}/5</span>
              </div>
            </div>
            <div class="survey-card__footer">
              <button class="btn btn--primary btn--sm" onclick="SurveysPage.viewSurvey(${survey.id})">${I18n.t('common.viewDetails')}</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;
  },

  showCreateSurveyModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">إنشاء استبيان جديد</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="create-survey-form">
          <div class="form-group">
            <label class="form-label">${I18n.t('surveys.eventName')}</label>
            <input type="text" name="title" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('surveys.type')}</label>
            <select name="type" class="form-select" required>
              <option value="student">استبيان الطلاب</option>
              <option value="teacher">${I18n.t('surveys.teacherEvaluation')}</option>
              <option value="parent">${I18n.t('surveys.parentFeedback')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">الفئة المستهدفة</label>
            <select name="targetAudience" class="form-select" required>
              <option value="all_students">جميع الطلاب</option>
              <option value="all_teachers">جميع المعلمين</option>
              <option value="all_parents">جميع أولياء الأمور</option>
              <option value="specific_grade">صف محدد</option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">تاريخ التسليم</label>
              <input type="date" name="dueDate" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">${I18n.t('surveys.status')}</label>
              <select name="status" class="form-select">
                <option value="draft">مسودة</option>
                <option value="active">${I18n.t('surveys.active')}</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea name="description" class="form-textarea" rows="3"></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="SurveysPage.submitCreateSurvey()">${I18n.t('surveys.createSurvey')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitCreateSurvey() {
    const form = document.getElementById('create-survey-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const surveyData = {
      title: formData.get('title'),
      type: formData.get('type'),
      targetAudience: formData.get('targetAudience'),
      dueDate: formData.get('dueDate'),
      status: formData.get('status'),
      questions: 0
    };

    SurveysData.createSurvey(surveyData);
    Toast.show('تم إنشاء الاستبيان بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadSurveys();
  },

  viewSurvey(id) {
    const survey = SurveysData.getSurveyById(id);
    if (!survey) return;

    const questions = SurveysData.getSurveyQuestions(id);
    const responses = SurveysData.getSurveyResponses(id);

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(survey.title)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('surveys.type')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getTypeLabel(survey.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('surveys.status')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getStatusLabel(survey.status))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('surveys.responses')}:</span>
          <span class="detail-value">${survey.responses} / ${survey.totalRecipients}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">متوسط التقييم:</span>
          <span class="detail-value">${survey.averageRating}/5</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">تاريخ الإنشاء:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(survey.createdDate))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">تاريخ التسليم:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(survey.dueDate))}</span>
        </div>
        ${questions.length > 0 ? `
          <div style="margin-top: 1.5rem;">
            <h4 style="margin-bottom: 1rem;">الأسئلة (${questions.length})</h4>
            ${questions.map(q => `
              <div style="padding: 0.75rem; background: var(--color-bg-subtle); border-radius: var(--border-radius); margin-bottom: 0.5rem;">
                <div style="font-weight: 500;">${Utils.escapeHtml(q.question)}</div>
                <div style="font-size: 0.875rem; color: var(--color-text-secondary);">النوع: ${Utils.escapeHtml(this.getQuestionTypeLabel(q.type))} | المقياس: 1-${q.scale}</div>
              </div>
            `).join('')}
          </div>
        ` : ''}
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
        <button class="btn btn--primary" onclick="SurveysPage.viewResponses(${survey.id})">${I18n.t('surveys.viewResponses')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewResponses(id) {
    const responses = SurveysData.getSurveyResponses(id);
    Toast.show(`جارٍ عرض ${responses.length} رد`, 'info');
  },

  editSurvey(id) {
    const survey = SurveysData.getSurveyById(id);
    if (!survey) return;

    Toast.show('ميزة تعديل الاستبيان قريباً', 'info');
  },

  deleteSurvey(id) {
    if (confirm('هل أنت متأكد من حذف هذا الاستبيان؟')) {
      SurveysData.deleteSurvey(id);
      Toast.show('تم حذف الاستبيان بنجاح', 'success');
      this.loadStats();
      this.loadSurveys();
    }
  },

  generateReport() {
    Toast.show('تم إنشاء تقرير الاستبيان', 'success');
  },

  getTypeLabel(type) {
    const labels = {
      student: 'طالب',
      teacher: 'معلم',
      parent: 'ولي أمر'
    };
    return labels[type] || type;
  },

  getQuestionTypeLabel(type) {
    const labels = {
      rating: 'تقييم',
      text: 'إجابة قصيرة',
      multiple_choice: 'اختيار من متعدد'
    };
    return labels[type] || type;
  },

  getTypeBadgeClass(type) {
    const classes = {
      student: 'primary',
      teacher: 'info',
      parent: 'warning'
    };
    return classes[type] || 'secondary';
  },

  getStatusLabel(status) {
    const labels = {
      active: 'نشط',
      closed: 'مغلق',
      draft: 'مسودة'
    };
    return labels[status] || status;
  },

  getStatusBadgeClass(status) {
    const classes = {
      active: 'success',
      closed: 'secondary',
      draft: 'warning'
    };
    return classes[status] || 'secondary';
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    SurveysPage.init();
    I18n.apply();
  }
});
