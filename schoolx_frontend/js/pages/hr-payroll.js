/* صفحة رواتب الموظفين */

const HrPayrollPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadSalaries();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-process-payroll')?.addEventListener('click', () => this.processPayroll());
    document.getElementById('btn-payslip')?.addEventListener('click', () => this.generatePayslip());
    document.getElementById('btn-add-deduction')?.addEventListener('click', () => this.showAddDeductionModal());

    document.getElementById('salary-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadSalaries(e.target.value);
    });

    document.getElementById('filter-department')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadSalaries();
    });

    document.getElementById('filter-month')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadSalaries();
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

        if (tabId === 'monthly') {
          this.loadMonthlySalary();
        } else if (tabId === 'history') {
          this.loadPaymentHistory();
        } else if (tabId === 'deductions') {
          this.loadDeductions();
        }
      });
    });
  },

  loadStats() {
    const stats = HrPayrollData.getStats();
    document.getElementById('stat-total').textContent = this.formatCurrency(stats.total);
    document.getElementById('stat-paid').textContent = this.formatCurrency(stats.paid);
    document.getElementById('stat-pending').textContent = this.formatCurrency(stats.pending);
    document.getElementById('stat-deductions').textContent = this.formatCurrency(stats.deductions);
  },

  loadSalaries(search = '') {
    let salaries = HrPayrollData.getSalaries();

    const departmentFilter = document.getElementById('filter-department')?.value;
    const monthFilter = document.getElementById('filter-month')?.value;

    if (departmentFilter) {
      salaries = salaries.filter(s => s.department === departmentFilter);
    }
    if (monthFilter) {
      salaries = salaries.filter(s => s.month === parseInt(monthFilter));
    }
    if (search) {
      salaries = salaries.filter(s =>
        s.employeeName.toLowerCase().includes(search.toLowerCase()) ||
        s.position.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderSalaries(salaries);
  },

  renderSalaries(salaries) {
    const tbody = document.getElementById('salaries-tbody');
    const emptyState = document.getElementById('salaries-empty');

    if (salaries.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = salaries.map(salary => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(salary.employeeName)}</div>
          <div class="text-muted">${Utils.escapeHtml(salary.position)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getDepartmentBadgeClass(salary.department))}">${Utils.escapeHtml(this.getDepartmentLabel(salary.department))}</span></td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.basicSalary))}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.totalAllowances))}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.totalDeductions))}</td>
        <td><span class="text-success font-semibold">${Utils.escapeHtml(this.formatCurrency(salary.netSalary))}</span></td>
        <td><span class="badge badge--${Utils.escapeHtml(salary.status === 'paid' ? 'success' : 'warning')}">${Utils.escapeHtml(salary.status === 'paid' ? 'مدفوع' : 'قيد الانتظار')}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.viewSalary(${Utils.jsArg(salary.id)})" title="عرض">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            ${salary.status === 'pending' ? `
              <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.paySalary(${Utils.jsArg(salary.id)})" title="دفع">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 0 0 7H17"/></svg>
              </button>
            ` : ''}
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadMonthlySalary() {
    const monthlySalary = HrPayrollData.getMonthlySalary();
    const tbody = document.getElementById('monthly-tbody');

    tbody.innerHTML = monthlySalary.map(salary => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(salary.employeeName)}</div>
        </td>
        <td>${Utils.escapeHtml(salary.daysWorked)} / ${Utils.escapeHtml(salary.totalDays)}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.basicSalary))}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.overtimePay))}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.bonus))}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(salary.totalDeductions))}</td>
        <td><span class="text-success font-semibold">${Utils.escapeHtml(this.formatCurrency(salary.netSalary))}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.viewSalaryDetails(${Utils.jsArg(salary.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadPaymentHistory() {
    const history = HrPayrollData.getPaymentHistory();
    const tbody = document.getElementById('history-tbody');

    tbody.innerHTML = history.map(record => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(record.period)}</div>
        </td>
        <td><span class="text-success font-semibold">${Utils.escapeHtml(this.formatCurrency(record.totalPaid))}</span></td>
        <td>${Utils.escapeHtml(record.employeesCount)} موظف</td>
        <td>${Utils.escapeHtml(Utils.formatDate(record.processedDate))}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.viewPaymentDetails(${Utils.jsArg(record.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadDeductions() {
    const deductions = HrPayrollData.getDeductions();
    const tbody = document.getElementById('deductions-tbody');

    tbody.innerHTML = deductions.map(deduction => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(deduction.name)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(deduction.type === 'percentage' ? 'info' : 'secondary')}">${Utils.escapeHtml(deduction.type === 'percentage' ? 'نسبة مئوية' : 'مبلغ ثابت')}</span></td>
        <td>${Utils.escapeHtml(deduction.percentage > 0 ? deduction.percentage + '%' : '-')}</td>
        <td>${Utils.escapeHtml(deduction.description)}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.editDeduction(${Utils.jsArg(deduction.id)})" title="تعديل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="HrPayrollPage.deleteDeduction(${Utils.jsArg(deduction.id)})" title="حذف">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  processPayroll() {
    Toast.show('جاري معالجة الرواتب...', 'info');
    setTimeout(() => {
      Toast.show('تم معالجة الرواتب بنجاح', 'success');
      this.loadStats();
      this.loadSalaries();
    }, 2000);
  },

  generatePayslip() {
    Toast.show('جاري إنشاء كشف الراتب...', 'info');
  },

  paySalary(id) {
    if (confirm('هل تريد تأكيد دفع هذا الراتب؟')) {
      HrPayrollData.updateSalaryStatus(id, 'paid');
      Toast.show('تم دفع الراتب بنجاح', 'success');
      this.loadStats();
      this.loadSalaries();
    }
  },

  viewSalary(id) {
    const salary = HrPayrollData.getSalaries().find(s => s.id === id);
    if (!salary) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تفاصيل الراتب - ${Utils.escapeHtml(salary.employeeName)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">القسم:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getDepartmentLabel(salary.department))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">المسمى الوظيفي:</span>
          <span class="detail-value">${Utils.escapeHtml(salary.position)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الراتب الأساسي:</span>
          <span class="detail-value">${Utils.escapeHtml(this.formatCurrency(salary.basicSalary))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">بدلات السكن:</span>
          <span class="detail-value">${Utils.escapeHtml(this.formatCurrency(salary.housingAllowance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">بدلات النقل:</span>
          <span class="detail-value">${Utils.escapeHtml(this.formatCurrency(salary.transportAllowance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">بدلات العلاج:</span>
          <span class="detail-value">${Utils.escapeHtml(this.formatCurrency(salary.medicalAllowance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">إجمالي البدلات:</span>
          <span class="detail-value text-success">${Utils.escapeHtml(this.formatCurrency(salary.totalAllowances))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">التأمينات الاجتماعية:</span>
          <span class="detail-value text-danger">${Utils.escapeHtml(this.formatCurrency(salary.socialInsurance))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الضريبة:</span>
          <span class="detail-value text-danger">${Utils.escapeHtml(this.formatCurrency(salary.tax))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">إجمالي الخصومات:</span>
          <span class="detail-value text-danger">${Utils.escapeHtml(this.formatCurrency(salary.totalDeductions))}</span>
        </div>
        <div class="detail-row" style="border-top: 2px solid var(--color-border); padding-top: 1rem; margin-top: 1rem;">
          <span class="detail-label font-semibold">صافي الراتب:</span>
          <span class="detail-value text-success font-semibold" style="font-size: 1.25rem;">${Utils.escapeHtml(this.formatCurrency(salary.netSalary))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الحالة:</span>
          <span class="detail-value">${Utils.escapeHtml(salary.status === 'paid' ? 'مدفوع' : 'قيد الانتظار')}</span>
        </div>
        ${salary.paymentDate ? `
          <div class="detail-row">
            <span class="detail-label">تاريخ الدفع:</span>
            <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(salary.paymentDate))}</span>
          </div>
        ` : ''}
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إغلاق</button>
        <button class="btn btn--primary" onclick="HrPayrollPage.printPayslip(${Utils.jsArg(salary.id)})">طباعة كشف الراتب</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewSalaryDetails(id) {
    Toast.show('عرض تفاصيل الراتب', 'info');
  },

  viewPaymentDetails(id) {
    Toast.show('عرض تفاصيل الدفعة', 'info');
  },

  showAddDeductionModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">إضافة خصم جديد</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="add-deduction-form">
          <div class="form-group">
            <label class="form-label">اسم الخصم</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">النوع</label>
            <select name="type" class="form-select" required>
              <option value="percentage">نسبة مئوية</option>
              <option value="fixed">مبلغ ثابت</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">النسبة (للنسبة المئوية)</label>
            <input type="number" name="percentage" class="form-input" min="0" max="100" value="0" />
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea name="description" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" onclick="HrPayrollPage.submitAddDeduction()">إضافة</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitAddDeduction() {
    const form = document.getElementById('add-deduction-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const deductionData = {
      name: formData.get('name'),
      type: formData.get('type'),
      percentage: parseFloat(formData.get('percentage')),
      description: formData.get('description')
    };

    HrPayrollData.addDeduction(deductionData);
    Toast.show('تم إضافة الخصم بنجاح', 'success');
    Modal.close();
    this.loadDeductions();
  },

  editDeduction(id) {
    Toast.show('تعديل الخصم', 'info');
  },

  deleteDeduction(id) {
    if (confirm('هل تريد حذف هذا الخصم؟')) {
      HrPayrollData.deleteDeduction(id);
      Toast.show('تم حذف الخصم بنجاح', 'success');
      this.loadDeductions();
    }
  },

  printPayslip(id) {
    Toast.show('جاري طباعة كشف الراتب...', 'info');
  },

  formatCurrency(amount) {
    return new Intl.NumberFormat('ar-IQ', {
      style: 'currency',
      currency: 'د.ع',
      minimumFractionDigits: 0
    }).format(amount);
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
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    HrPayrollPage.init();
    I18n.apply();
  }
});
