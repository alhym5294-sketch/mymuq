/* صفحة تقييم أداء الموظفين */

const HrPerformancePage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadEvaluations();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-new-evaluation')?.addEventListener('click', () => this.showNewEvaluationModal());
    document.getElementById('btn-report')?.addEventListener('click', () => this.generateReport());
    document.getElementById('btn-add-criterion')?.addEventListener('click', () => this.showAddCriterionModal());

    document.getElementById('evaluation-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadEvaluations(e.target.value);
    });

    document.getElementById('filter-year')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadEvaluations();
    });

    document.getElementById('filter-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadEvaluations();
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

        if (tabId === 'teachers') {
          this.loadTeacherPerformance();
        } else if (tabId === 'staff') {
          this.loadStaffPerformance();
        } else if (tabId === 'criteria') {
          this.loadCriteria();
        }
      });
    });
  },

  loadStats() {
    const stats = HrPerformanceData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-completed').textContent = stats.completed;
    document.getElementById('stat-pending').textContent = stats.pending;
    document.getElementById('stat-avg').textContent = stats.avg + '/100';
  },

  loadEvaluations(search = '') {
    let evaluations = HrPerformanceData.getEvaluations();

    const yearFilter = document.getElementById('filter-year')?.value;
    const statusFilter = document.getElementById('filter-status')?.value;

    if (yearFilter) {
      evaluations = evaluations.filter(e => e.evaluationPeriod.includes(yearFilter));
    }
    if (statusFilter) {
      evaluations = evaluations.filter(e => e.status === statusFilter);
    }
    if (search) {
      evaluations = evaluations.filter(e =>
        e.employeeName.toLowerCase().includes(search.toLowerCase()) ||
        e.position.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderEvaluations(evaluations);
  },

  renderEvaluations(evaluations) {
    const tbody = document.getElementById('evaluations-tbody');
    const emptyState = document.getElementById('evaluations-empty');

    if (evaluations.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = evaluations.map(evaluation => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(evaluation.employeeName)}</div>
          <div class="text-muted">${Utils.escapeHtml(evaluation.position)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getDepartmentBadgeClass(evaluation.department))}">${Utils.escapeHtml(this.getDepartmentLabel(evaluation.department))}</span></td>
        <td>${Utils.escapeHtml(evaluation.evaluationPeriod)}</td>
        <td>
          <div class="score-display">
            <span class="score-display__value ${Utils.escapeHtml(this.getScoreClass(evaluation.overallScore))}">${Utils.escapeHtml(evaluation.overallScore)}</span>
            <span class="score-display__max">/100</span>
          </div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getRatingBadgeClass(evaluation.rating))}">${Utils.escapeHtml(this.getRatingLabel(evaluation.rating))}</span></td>
        <td>${Utils.escapeHtml(evaluation.evaluator)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(evaluation.status === 'completed' ? 'success' : 'warning')}">${Utils.escapeHtml(evaluation.status === 'completed' ? 'مكتمل' : 'قيد المراجعة')}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.viewEvaluation(${Utils.jsArg(evaluation.id)})" title="عرض">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            ${evaluation.status === 'pending' ? `
              <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.completeEvaluation(${Utils.jsArg(evaluation.id)})" title="إكمال">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
              </button>
            ` : ''}
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadTeacherPerformance() {
    const performance = HrPerformanceData.getTeacherPerformance();
    const tbody = document.getElementById('teachers-tbody');

    tbody.innerHTML = performance.map(p => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(p.teacherName)}</div>
        </td>
        <td>${Utils.escapeHtml(p.subject)}</td>
        <td><span class="text-success font-semibold">${Utils.escapeHtml(p.currentScore)}</span></td>
        <td>${Utils.escapeHtml(p.previousScore)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(p.trend === 'improving' ? 'success' : 'danger')}">${Utils.escapeHtml(p.trend === 'improving' ? 'تحسن' : 'تراجع')}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.viewTeacherDetails(${Utils.jsArg(p.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadStaffPerformance() {
    const performance = HrPerformanceData.getStaffPerformance();
    const tbody = document.getElementById('staff-tbody');

    tbody.innerHTML = performance.map(p => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(p.staffName)}</div>
        </td>
        <td>${Utils.escapeHtml(p.position)}</td>
        <td><span class="text-success font-semibold">${Utils.escapeHtml(p.currentScore)}</span></td>
        <td>${Utils.escapeHtml(p.previousScore)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(p.trend === 'improving' ? 'success' : 'danger')}">${Utils.escapeHtml(p.trend === 'improving' ? 'تحسن' : 'تراجع')}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.viewStaffDetails(${Utils.jsArg(p.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadCriteria() {
    const criteria = HrPerformanceData.getCriteria();
    const tbody = document.getElementById('criteria-tbody');

    tbody.innerHTML = criteria.map(c => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(c.name)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getCategoryBadgeClass(c.category))}">${Utils.escapeHtml(this.getCategoryLabel(c.category))}</span></td>
        <td>${Utils.escapeHtml(c.weight)}%</td>
        <td>${Utils.escapeHtml(c.description)}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.editCriterion(${Utils.jsArg(c.id)})" title="تعديل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="HrPerformancePage.deleteCriterion(${Utils.jsArg(c.id)})" title="حذف">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  showNewEvaluationModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تقييم أداء جديد</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="new-evaluation-form">
          <div class="form-group">
            <label class="form-label">الموظف</label>
            <select name="employeeId" class="form-select" required>
              <option value="1">سارة محمد</option>
              <option value="2">علي حسن</option>
              <option value="3">فاطمة الزهراء</option>
              <option value="4">عمر خالد</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">فترة التقييم</label>
            <input type="text" name="evaluationPeriod" class="form-input" placeholder="مثال: 2024-2025" required />
          </div>
          <div class="form-group">
            <label class="form-label">المقيم</label>
            <input type="text" name="evaluator" class="form-input" required />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" onclick="HrPerformancePage.submitNewEvaluation()">بدء التقييم</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitNewEvaluation() {
    const form = document.getElementById('new-evaluation-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const employeeId = parseInt(formData.get('employeeId'));
    const employees = {
      1: { name: 'سارة محمد', department: 'teaching', position: 'معلمة رياضيات' },
      2: { name: 'علي حسن', department: 'teaching', position: 'معلم فيزياء' },
      3: { name: 'فاطمة الزهراء', department: 'teaching', position: 'معلمة أحياء' },
      4: { name: 'عمر خالد', department: 'admin', position: 'محاسب' }
    };

    const evaluationData = {
      employeeId: employeeId,
      employeeName: employees[employeeId].name,
      department: employees[employeeId].department,
      position: employees[employeeId].position,
      evaluationPeriod: formData.get('evaluationPeriod'),
      evaluator: formData.get('evaluator'),
      overallScore: 0,
      rating: 'pending',
      criteriaScores: {}
    };

    HrPerformanceData.addEvaluation(evaluationData);
    Toast.show('تم إنشاء التقييم بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadEvaluations();
  },

  completeEvaluation(id) {
    const evaluation = HrPerformanceData.getEvaluations().find(e => e.id === id);
    if (!evaluation) return;

    this.showEvaluationForm(evaluation);
  },

  showEvaluationForm(evaluation) {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تقييم ${Utils.escapeHtml(evaluation.employeeName)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="evaluation-form">
          <input type="hidden" name="evaluationId" value="${Utils.escapeHtml(evaluation.id)}" />
          <div class="form-group">
            <label class="form-label">جودة التدريس (30%)</label>
            <input type="number" name="teachingQuality" class="form-input" min="0" max="100" value="${Utils.escapeHtml(evaluation.criteriaScores.teachingQuality || 0)}" />
          </div>
          <div class="form-group">
            <label class="form-label">المواعدة (15%)</label>
            <input type="number" name="punctuality" class="form-input" min="0" max="100" value="${Utils.escapeHtml(evaluation.criteriaScores.punctuality || 0)}" />
          </div>
          <div class="form-group">
            <label class="form-label">العمل الجماعي (15%)</label>
            <input type="number" name="teamwork" class="form-input" min="0" max="100" value="${Utils.escapeHtml(evaluation.criteriaScores.teamwork || 0)}" />
          </div>
          <div class="form-group">
            <label class="form-label">الابتكار (20%)</label>
            <input type="number" name="innovation" class="form-input" min="0" max="100" value="${Utils.escapeHtml(evaluation.criteriaScores.innovation || 0)}" />
          </div>
          <div class="form-group">
            <label class="form-label">التواصل (20%)</label>
            <input type="number" name="communication" class="form-input" min="0" max="100" value="${Utils.escapeHtml(evaluation.criteriaScores.communication || 0)}" />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" onclick="HrPerformancePage.submitEvaluationForm()">حفظ التقييم</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitEvaluationForm() {
    const form = document.getElementById('evaluation-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const evaluationId = parseInt(formData.get('evaluationId'));

    const criteriaScores = {
      teachingQuality: parseInt(formData.get('teachingQuality')),
      punctuality: parseInt(formData.get('punctuality')),
      teamwork: parseInt(formData.get('teamwork')),
      innovation: parseInt(formData.get('innovation')),
      communication: parseInt(formData.get('communication'))
    };

    const overallScore = Math.round(
      (criteriaScores.teachingQuality * 0.30) +
      (criteriaScores.punctuality * 0.15) +
      (criteriaScores.teamwork * 0.15) +
      (criteriaScores.innovation * 0.20) +
      (criteriaScores.communication * 0.20)
    );

    const rating = overallScore >= 90 ? 'excellent' : overallScore >= 75 ? 'good' : overallScore >= 60 ? 'satisfactory' : 'needs_improvement';

    const evaluation = HrPerformanceData.getEvaluations().find(e => e.id === evaluationId);
    if (evaluation) {
      evaluation.criteriaScores = criteriaScores;
      evaluation.overallScore = overallScore;
      evaluation.rating = rating;
      evaluation.status = 'completed';
      evaluation.evaluatedDate = new Date().toISOString().split('T')[0];
    }

    Toast.show('تم حفظ التقييم بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadEvaluations();
  },

  viewEvaluation(id) {
    const evaluation = HrPerformanceData.getEvaluations().find(e => e.id === id);
    if (!evaluation) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تفاصيل التقييم - ${Utils.escapeHtml(evaluation.employeeName)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">القسم:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getDepartmentLabel(evaluation.department))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">المسمى الوظيفي:</span>
          <span class="detail-value">${Utils.escapeHtml(evaluation.position)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">فترة التقييم:</span>
          <span class="detail-value">${Utils.escapeHtml(evaluation.evaluationPeriod)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">المقيم:</span>
          <span class="detail-value">${Utils.escapeHtml(evaluation.evaluator)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الدرجة الإجمالية:</span>
          <span class="detail-value font-semibold">${Utils.escapeHtml(evaluation.overallScore)}/100</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">التقييم:</span>
          <span class="detail-value"><span class="badge badge--${Utils.escapeHtml(this.getRatingBadgeClass(evaluation.rating))}">${Utils.escapeHtml(this.getRatingLabel(evaluation.rating))}</span></span>
        </div>
        <div style="margin-top: 1.5rem;">
          <h4 style="margin-bottom: 1rem;">درجات المعايير</h4>
          ${Object.entries(evaluation.criteriaScores).map(([key, value]) => `
            <div style="margin-bottom: 0.75rem;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
                <span>${Utils.escapeHtml(this.getCriterionLabel(key))}</span>
                <span class="font-semibold">${Utils.escapeHtml(value)}/100</span>
              </div>
              <div class="progress-bar" style="width: 100%; height: 8px; background: var(--color-bg-subtle); border-radius: 4px; overflow: hidden;">
                <div style="width: ${Utils.escapeHtml(value)}%; height: 100%; background: ${Utils.escapeHtml(this.getScoreColor(value))};"></div>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إغلاق</button>
        <button class="btn btn--primary" onclick="HrPerformancePage.printEvaluation(${Utils.jsArg(evaluation.id)})">طباعة التقييم</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewTeacherDetails(id) {
    Toast.show('عرض تفاصيل المعلم', 'info');
  },

  viewStaffDetails(id) {
    Toast.show('عرض تفاصيل الموظف', 'info');
  },

  showAddCriterionModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">إضافة معيار تقييم</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="add-criterion-form">
          <div class="form-group">
            <label class="form-label">اسم المعيار</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">الفئة</label>
            <select name="category" class="form-select" required>
              <option value="teaching">التدريس</option>
              <option value="behavior">السلوك</option>
              <option value="skills">المهارات</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">الوزن (%)</label>
            <input type="number" name="weight" class="form-input" min="0" max="100" required />
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea name="description" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" onclick="HrPerformancePage.submitAddCriterion()">إضافة</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitAddCriterion() {
    const form = document.getElementById('add-criterion-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const criterionData = {
      name: formData.get('name'),
      category: formData.get('category'),
      weight: parseInt(formData.get('weight')),
      description: formData.get('description')
    };

    HrPerformanceData.addCriterion(criterionData);
    Toast.show('تم إضافة المعيار بنجاح', 'success');
    Modal.close();
    this.loadCriteria();
  },

  editCriterion(id) {
    Toast.show('تعديل المعيار', 'info');
  },

  deleteCriterion(id) {
    if (confirm('هل تريد حذف هذا المعيار؟')) {
      HrPerformanceData.deleteCriterion(id);
      Toast.show('تم حذف المعيار بنجاح', 'success');
      this.loadCriteria();
    }
  },

  generateReport() {
    Toast.show('جاري إنشاء تقرير التقييمات...', 'info');
  },

  printEvaluation(id) {
    Toast.show('جاري طباعة التقييم...', 'info');
  },

  getRatingLabel(rating) {
    const labels = {
      excellent: 'ممتاز',
      good: 'جيد جداً',
      satisfactory: 'مقبول',
      needs_improvement: 'يحتاج تحسين',
      pending: 'قيد الانتظار'
    };
    return labels[rating] || rating;
  },

  getRatingBadgeClass(rating) {
    const classes = {
      excellent: 'success',
      good: 'primary',
      satisfactory: 'info',
      needs_improvement: 'danger',
      pending: 'warning'
    };
    return classes[rating] || 'secondary';
  },

  getScoreClass(score) {
    if (score >= 90) return 'text-success';
    if (score >= 75) return 'text-primary';
    if (score >= 60) return 'text-warning';
    return 'text-danger';
  },

  getScoreColor(score) {
    if (score >= 90) return 'var(--color-success)';
    if (score >= 75) return 'var(--color-primary)';
    if (score >= 60) return 'var(--color-warning)';
    return 'var(--color-danger)';
  },

  getDepartmentLabel(department) {
    const labels = {
      teaching: 'التدريس',
      admin: 'الإدارة',
      support: 'الدعم'
    };
    return labels[department] || department;
  },

  getDepartmentBadgeClass(department) {
    const classes = {
      teaching: 'primary',
      admin: 'info',
      support: 'warning'
    };
    return classes[department] || 'secondary';
  },

  getCategoryLabel(category) {
    const labels = {
      teaching: 'التدريس',
      behavior: 'السلوك',
      skills: 'المهارات'
    };
    return labels[category] || category;
  },

  getCategoryBadgeClass(category) {
    const classes = {
      teaching: 'primary',
      behavior: 'warning',
      skills: 'info'
    };
    return classes[category] || 'secondary';
  },

  getCriterionLabel(key) {
    const labels = {
      teachingQuality: 'جودة التدريس',
      punctuality: 'المواعدة',
      teamwork: 'العمل الجماعي',
      innovation: 'الابتكار',
      communication: 'التواصل'
    };
    return labels[key] || key;
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    HrPerformancePage.init();
    I18n.apply();
  }
});
