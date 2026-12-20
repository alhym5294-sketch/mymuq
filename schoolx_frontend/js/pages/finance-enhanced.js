// Finance Enhanced Page JavaScript

const FinanceEnhanced = {
  data: {
    fees: [],
    installments: [],
    payments: [],
    expenses: [],
    alerts: [],
    students: [
      { id: 1, name: 'أحمد محمد', grade: '1' },
      { id: 2, name: 'علي حسن', grade: '2' },
      { id: 3, name: 'عمر خالد', grade: '3' },
      { id: 4, name: 'يوسف أحمد', grade: '4' },
      { id: 5, name: 'كريم علي', grade: '5' },
      { id: 6, name: 'محمود حسن', grade: '6' }
    ],
    charts: {}
  },

  init() {
    this.loadData();
    this.bindEvents();
    this.renderAll();
    this.initCharts();
    this.updateStats();
  },

  loadData() {
    // Load from localStorage or use default data
    const storedFees = Utils.storage.get('fees');
    const storedInstallments = Utils.storage.get('installments');
    const storedPayments = Utils.storage.get('payments');
    const storedExpenses = Utils.storage.get('expenses');
    const storedAlerts = Utils.storage.get('financeAlerts');

    if (storedFees) {
      this.data.fees = storedFees;
    } else {
      this.data.fees = [
        { id: 1, studentId: 1, totalAmount: 500000, paidAmount: 500000, status: 'paid' },
        { id: 2, studentId: 2, totalAmount: 500000, paidAmount: 250000, status: 'partial' },
        { id: 3, studentId: 3, totalAmount: 500000, paidAmount: 0, status: 'unpaid' },
        { id: 4, studentId: 4, totalAmount: 500000, paidAmount: 500000, status: 'paid' },
        { id: 5, studentId: 5, totalAmount: 500000, paidAmount: 150000, status: 'partial' },
        { id: 6, studentId: 6, totalAmount: 500000, paidAmount: 500000, status: 'paid' }
      ];
      Utils.storage.set('fees', this.data.fees);
    }

    if (storedInstallments) {
      this.data.installments = storedInstallments;
    } else {
      this.data.installments = [
        { id: 1, studentId: 2, amount: 125000, dueDate: '2026-11-01', paidDate: null, status: 'pending' },
        { id: 2, studentId: 2, amount: 125000, dueDate: '2026-12-01', paidDate: null, status: 'pending' },
        { id: 3, studentId: 5, amount: 125000, dueDate: '2026-10-25', paidDate: null, status: 'overdue' }
      ];
      Utils.storage.set('installments', this.data.installments);
    }

    if (storedPayments) {
      this.data.payments = storedPayments;
    } else {
      this.data.payments = [
        { id: 1, studentId: 1, amount: 500000, method: 'cash', date: '2026-09-01', reference: 'REF001' },
        { id: 2, studentId: 2, amount: 250000, method: 'bank', date: '2026-09-15', reference: 'REF002' },
        { id: 3, studentId: 4, amount: 500000, method: 'card', date: '2026-09-10', reference: 'REF003' }
      ];
      Utils.storage.set('payments', this.data.payments);
    }

    if (storedExpenses) {
      this.data.expenses = storedExpenses;
    } else {
      this.data.expenses = [
        { id: 1, category: 'salaries', description: 'رواتب المعلمين', amount: 2000000, date: '2026-10-01' },
        { id: 2, category: 'utilities', description: 'فاتورة الكهرباء', amount: 150000, date: '2026-10-05' },
        { id: 3, category: 'supplies', description: 'مستلزمات دراسية', amount: 50000, date: '2026-10-10' },
        { id: 4, category: 'maintenance', description: 'صيانة المكيفات', amount: 100000, date: '2026-10-15' }
      ];
      Utils.storage.set('expenses', this.data.expenses);
    }

    if (storedAlerts) {
      this.data.alerts = storedAlerts;
    } else {
      this.data.alerts = [
        { id: 1, type: 'overdue', priority: 'high', title: 'قسط متأخر', description: 'الطالب كريم علي لديه قسط متأخر', date: '2026-10-25', read: false },
        { id: 2, type: 'warning', priority: 'medium', title: 'رسوم غير مدفوعة', description: 'الطالب عمر خالد لم يدفع أي رسوم', date: '2026-10-26', read: false },
        { id: 3, type: 'info', priority: 'low', title: 'دفعة جديدة', description: 'تم استلام دفعة من الطالب أحمد محمد', date: '2026-10-26', read: true }
      ];
      Utils.storage.set('financeAlerts', this.data.alerts);
    }
  },

  saveData() {
    Utils.storage.set('fees', this.data.fees);
    Utils.storage.set('installments', this.data.installments);
    Utils.storage.set('payments', this.data.payments);
    Utils.storage.set('expenses', this.data.expenses);
    Utils.storage.set('financeAlerts', this.data.alerts);
  },

  bindEvents() {
    // Tab switching
    document.querySelectorAll('.tab__button').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const tab = e.target.dataset.tab;
        this.switchTab(tab);
      });
    });

    // Collect fee
    document.getElementById('btn-collect-fee').addEventListener('click', () => this.openCollectModal());
    document.getElementById('btn-save-collection').addEventListener('click', () => this.saveCollection());

    // Add expense
    document.getElementById('btn-add-expense').addEventListener('click', () => this.openExpenseModal());
    document.getElementById('btn-save-expense').addEventListener('click', () => this.saveExpense());

    // Export
    document.getElementById('btn-export-excel').addEventListener('click', () => this.exportExcel());
    document.getElementById('btn-export-pdf').addEventListener('click', () => this.exportPDF());

    // Alerts
    document.getElementById('btn-mark-all-read').addEventListener('click', () => this.markAllRead());

    // Search and filters
    document.getElementById('fees-search').addEventListener('input', () => this.filterFees());
    document.getElementById('filter-fees-grade').addEventListener('change', () => this.filterFees());
    document.getElementById('filter-fees-status').addEventListener('change', () => this.filterFees());

    document.getElementById('installments-search').addEventListener('input', () => this.filterInstallments());
    document.getElementById('filter-installments-status').addEventListener('change', () => this.filterInstallments());

    document.getElementById('payments-search').addEventListener('input', () => this.filterPayments());
    document.getElementById('filter-payments-method').addEventListener('change', () => this.filterPayments());

    document.getElementById('expenses-search').addEventListener('input', () => this.filterExpenses());
    document.getElementById('filter-expenses-category').addEventListener('change', () => this.filterExpenses());

    // Modal close buttons
    document.querySelectorAll('[data-close-modal]').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const modal = e.target.closest('.modal');
        if (modal) modal.hidden = true;
      });
    });
  },

  switchTab(tabName) {
    document.querySelectorAll('.tab__button').forEach(btn => {
      btn.classList.toggle('tab__button--active', btn.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-content').forEach(content => {
      content.classList.toggle('tab-content--active', content.id === tabName);
    });
  },

  renderAll() {
    this.renderFees();
    this.renderInstallments();
    this.renderPayments();
    this.renderExpenses();
    this.renderAlerts();
    this.populateStudentSelect();
  },

  updateStats() {
    const collected = this.data.payments.reduce((sum, p) => sum + p.amount, 0);
    const pending = this.data.fees.filter(f => f.status === 'partial' || f.status === 'unpaid')
      .reduce((sum, f) => sum + (f.totalAmount - f.paidAmount), 0);
    const overdue = this.data.installments.filter(i => i.status === 'overdue')
      .reduce((sum, i) => sum + i.amount, 0);
    const expenses = this.data.expenses.reduce((sum, e) => sum + e.amount, 0);
    const netProfit = collected - expenses;
    const alerts = this.data.alerts.filter(a => !a.read).length;

    document.getElementById('stat-collected').textContent = this.formatCurrency(collected);
    document.getElementById('stat-pending').textContent = this.formatCurrency(pending);
    document.getElementById('stat-overdue').textContent = this.formatCurrency(overdue);
    document.getElementById('stat-expenses').textContent = this.formatCurrency(expenses);
    document.getElementById('stat-net-profit').textContent = this.formatCurrency(netProfit);
    document.getElementById('stat-alerts').textContent = alerts;

    // Update forecasts
    document.getElementById('forecast-revenue').textContent = this.formatCurrency(collected * 1.15);
    document.getElementById('forecast-expenses').textContent = this.formatCurrency(expenses * 1.1);
    document.getElementById('forecast-profit').textContent = this.formatCurrency(netProfit * 1.2);
    document.getElementById('forecast-growth').textContent = '+15%';
  },

  renderFees() {
    const tbody = document.getElementById('fees-tbody');
    const empty = document.getElementById('fees-empty');
    const filtered = this.getFilteredFees();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = filtered.map(fee => {
      const student = this.data.students.find(s => s.id === fee.studentId);
      const remaining = fee.totalAmount - fee.paidAmount;
      return `
        <tr>
          <td>${Utils.escapeHtml(fee.studentId)}</td>
          <td>${Utils.escapeHtml(student ? student.name : 'غير معروف')}</td>
          <td>${Utils.escapeHtml(student ? this.getGradeLabel(student.grade) : '-')}</td>
          <td>${Utils.escapeHtml(this.formatCurrency(fee.totalAmount))}</td>
          <td>${Utils.escapeHtml(this.formatCurrency(fee.paidAmount))}</td>
          <td>${Utils.escapeHtml(this.formatCurrency(remaining))}</td>
          <td><span class="status-badge status-badge--${Utils.escapeHtml(fee.status)}">${Utils.escapeHtml(this.getStatusLabel(fee.status))}</span></td>
          <td>
            <div class="action-buttons">
              <button class="btn--icon btn--view" onclick="FinanceEnhanced.viewFee(${Utils.jsArg(fee.id)})">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              </button>
              <button class="btn--icon btn--edit" onclick="FinanceEnhanced.editFee(${Utils.jsArg(fee.id)})">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderInstallments() {
    const tbody = document.getElementById('installments-tbody');
    const empty = document.getElementById('installments-empty');
    const filtered = this.getFilteredInstallments();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = filtered.map(installment => {
      const student = this.data.students.find(s => s.id === installment.studentId);
      return `
        <tr>
          <td>#${Utils.escapeHtml(installment.id)}</td>
          <td>${Utils.escapeHtml(installment.studentId)}</td>
          <td>${Utils.escapeHtml(student ? student.name : 'غير معروف')}</td>
          <td>${Utils.escapeHtml(this.formatCurrency(installment.amount))}</td>
          <td>${Utils.escapeHtml(installment.dueDate)}</td>
          <td>${Utils.escapeHtml(installment.paidDate || '-')}</td>
          <td><span class="status-badge status-badge--${Utils.escapeHtml(installment.status)}">${Utils.escapeHtml(this.getStatusLabel(installment.status))}</span></td>
          <td>
            <div class="action-buttons">
              <button class="btn--icon btn--edit" onclick="FinanceEnhanced.payInstallment(${Utils.jsArg(installment.id)})">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderPayments() {
    const tbody = document.getElementById('payments-tbody');
    const empty = document.getElementById('payments-empty');
    const filtered = this.getFilteredPayments();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = filtered.map(payment => {
      const student = this.data.students.find(s => s.id === payment.studentId);
      return `
        <tr>
          <td>#${Utils.escapeHtml(payment.id)}</td>
          <td>${Utils.escapeHtml(payment.studentId)}</td>
          <td>${Utils.escapeHtml(student ? student.name : 'غير معروف')}</td>
          <td>${Utils.escapeHtml(this.formatCurrency(payment.amount))}</td>
          <td><span class="payment-badge">${Utils.escapeHtml(this.getPaymentMethodLabel(payment.method))}</span></td>
          <td>${Utils.escapeHtml(payment.date)}</td>
          <td>${Utils.escapeHtml(payment.reference || '-')}</td>
          <td>
            <div class="action-buttons">
              <button class="btn--icon btn--view" onclick="FinanceEnhanced.viewPayment(${Utils.jsArg(payment.id)})">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderExpenses() {
    const tbody = document.getElementById('expenses-tbody');
    const empty = document.getElementById('expenses-empty');
    const filtered = this.getFilteredExpenses();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = filtered.map(expense => `
      <tr>
        <td>#${Utils.escapeHtml(expense.id)}</td>
        <td>${Utils.escapeHtml(this.getCategoryLabel(expense.category))}</td>
        <td>${Utils.escapeHtml(expense.description)}</td>
        <td>${Utils.escapeHtml(this.formatCurrency(expense.amount))}</td>
        <td>${Utils.escapeHtml(expense.date)}</td>
        <td>
          <div class="action-buttons">
            <button class="btn--icon btn--edit" onclick="FinanceEnhanced.editExpense(${Utils.jsArg(expense.id)})">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn--icon btn--delete" onclick="FinanceEnhanced.deleteExpense(${Utils.jsArg(expense.id)})">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  renderAlerts() {
    const container = document.getElementById('alerts-list');
    const empty = document.getElementById('alerts-empty');

    if (this.data.alerts.length === 0) {
      container.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    container.innerHTML = this.data.alerts.map(alert => `
      <div class="alert-item alert-item--${Utils.escapeHtml(alert.priority)}">
        <div class="alert-item__icon">${Utils.escapeHtml(this.getAlertIcon(alert.type))}</div>
        <div class="alert-item__content">
          <div class="alert-item__title">${Utils.escapeHtml(alert.title)}</div>
          <div class="alert-item__description">${Utils.escapeHtml(alert.description)}</div>
          <div class="alert-item__date">${Utils.escapeHtml(alert.date)}</div>
        </div>
        <div class="alert-item__actions">
          <button class="btn--icon btn--view" onclick="FinanceEnhanced.markAlertRead(${Utils.jsArg(alert.id)})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 13l4 4L19 7"/></svg>
          </button>
        </div>
      </div>
    `).join('');
  },

  populateStudentSelect() {
    const select = document.getElementById('collect-student');
    select.innerHTML = '<option value="">اختر الطالب</option>' + 
      this.data.students.map(s => `<option value="${Utils.escapeHtml(s.id)}">${Utils.escapeHtml(s.name)} - ${Utils.escapeHtml(this.getGradeLabel(s.grade))}</option>`).join('');
  },

  // Filter methods
  getFilteredFees() {
    const search = document.getElementById('fees-search').value.toLowerCase();
    const grade = document.getElementById('filter-fees-grade').value;
    const status = document.getElementById('filter-fees-status').value;

    return this.data.fees.filter(f => {
      const student = this.data.students.find(s => s.id === f.studentId);
      const matchSearch = !search || (student && student.name.toLowerCase().includes(search));
      const matchGrade = !grade || (student && student.grade === grade);
      const matchStatus = !status || f.status === status;
      return matchSearch && matchGrade && matchStatus;
    });
  },

  getFilteredInstallments() {
    const search = document.getElementById('installments-search').value.toLowerCase();
    const status = document.getElementById('filter-installments-status').value;

    return this.data.installments.filter(i => {
      const student = this.data.students.find(s => s.id === i.studentId);
      const matchSearch = !search || (student && student.name.toLowerCase().includes(search));
      const matchStatus = !status || i.status === status;
      return matchSearch && matchStatus;
    });
  },

  getFilteredPayments() {
    const search = document.getElementById('payments-search').value.toLowerCase();
    const method = document.getElementById('filter-payments-method').value;

    return this.data.payments.filter(p => {
      const student = this.data.students.find(s => s.id === p.studentId);
      const matchSearch = !search || (student && student.name.toLowerCase().includes(search));
      const matchMethod = !method || p.method === method;
      return matchSearch && matchMethod;
    });
  },

  getFilteredExpenses() {
    const search = document.getElementById('expenses-search').value.toLowerCase();
    const category = document.getElementById('filter-expenses-category').value;

    return this.data.expenses.filter(e => {
      const matchSearch = !search || e.description.toLowerCase().includes(search);
      const matchCategory = !category || e.category === category;
      return matchSearch && matchCategory;
    });
  },

  filterFees() { this.renderFees(); },
  filterInstallments() { this.renderInstallments(); },
  filterPayments() { this.renderPayments(); },
  filterExpenses() { this.renderExpenses(); },

  // Modal methods
  openCollectModal() {
    document.getElementById('collect-fee-form').reset();
    document.getElementById('collect-fee-modal').hidden = false;
  },

  openExpenseModal() {
    document.getElementById('expense-form').reset();
    document.getElementById('expense-date').value = new Date().toISOString().split('T')[0];
    document.getElementById('expense-modal').hidden = false;
  },

  // CRUD operations
  saveCollection() {
    const studentId = parseInt(document.getElementById('collect-student').value);
    const amount = parseFloat(document.getElementById('collect-amount').value);
    const method = document.getElementById('collect-method').value;
    const reference = document.getElementById('collect-reference').value;

    if (!studentId || !amount) {
      Toast.show('يرجى ملء جميع الحقول المطلوبة', 'error');
      return;
    }

    const payment = {
      id: Date.now(),
      studentId,
      amount,
      method,
      date: new Date().toISOString().split('T')[0],
      reference
    };

    this.data.payments.push(payment);

    // Update fee
    const fee = this.data.fees.find(f => f.studentId === studentId);
    if (fee) {
      fee.paidAmount += amount;
      if (fee.paidAmount >= fee.totalAmount) {
        fee.status = 'paid';
      } else {
        fee.status = 'partial';
      }
    }

    this.saveData();
    this.renderFees();
    this.renderPayments();
    this.updateStats();
    document.getElementById('collect-fee-modal').hidden = true;
    Toast.show('تم تحصيل الرسوم بنجاح', 'success');
  },

  saveExpense() {
    const expense = {
      id: Date.now(),
      category: document.getElementById('expense-category').value,
      description: document.getElementById('expense-description').value,
      amount: parseFloat(document.getElementById('expense-amount').value),
      date: document.getElementById('expense-date').value
    };

    if (!expense.category || !expense.description || !expense.amount || !expense.date) {
      Toast.show('يرجى ملء جميع الحقول المطلوبة', 'error');
      return;
    }

    this.data.expenses.push(expense);
    this.saveData();
    this.renderExpenses();
    this.updateStats();
    this.updateCharts();
    document.getElementById('expense-modal').hidden = true;
    Toast.show('تم إضافة المصروف بنجاح', 'success');
  },

  // Edit/Delete methods
  editExpense(id) {
    const expense = this.data.expenses.find(e => e.id === id);
    if (expense) {
      document.getElementById('expense-category').value = expense.category;
      document.getElementById('expense-description').value = expense.description;
      document.getElementById('expense-amount').value = expense.amount;
      document.getElementById('expense-date').value = expense.date;
      document.getElementById('expense-modal').hidden = false;
    }
  },

  deleteExpense(id) {
    if (confirm('هل أنت متأكد من حذف هذا المصروف؟')) {
      this.data.expenses = this.data.expenses.filter(e => e.id !== id);
      this.saveData();
      this.renderExpenses();
      this.updateStats();
      this.updateCharts();
      Toast.show('تم حذف المصروف بنجاح', 'success');
    }
  },

  payInstallment(id) {
    const installment = this.data.installments.find(i => i.id === id);
    if (installment) {
      installment.paidDate = new Date().toISOString().split('T')[0];
      installment.status = 'paid';
      this.saveData();
      this.renderInstallments();
      this.updateStats();
      Toast.show('تم دفع القسط بنجاح', 'success');
    }
  },

  // Alert methods
  markAlertRead(id) {
    const alert = this.data.alerts.find(a => a.id === id);
    if (alert) {
      alert.read = true;
      this.saveData();
      this.renderAlerts();
      this.updateStats();
    }
  },

  markAllRead() {
    this.data.alerts.forEach(a => a.read = true);
    this.saveData();
    this.renderAlerts();
    this.updateStats();
    Toast.show('تم تعريف جميع التنبيهات كمقروءة', 'success');
  },

  // Export methods
  exportExcel() {
    const data = {
      fees: this.data.fees,
      payments: this.data.payments,
      expenses: this.data.expenses,
      generatedAt: new Date().toISOString()
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `finance-report-${new Date().toISOString().split('T')[0]}.json`;
    a.click();
    URL.revokeObjectURL(url);
    Toast.show('تم تصدير التقرير بنجاح', 'success');
  },

  exportPDF() {
    Toast.show('سيتم تنفيذ تصدير PDF قريباً', 'info');
  },

  // Report generation
  generateReport(type) {
    Toast.show(`جاري إنشاء تقرير ${type}...`, 'info');
    // In a real implementation, this would generate a detailed report
  },

  // Charts
  initCharts() {
    this.initRevenueExpensesChart();
    this.initExpensesDistributionChart();
    this.initYearlyComparisonChart();
    this.initCollectionStatusChart();
  },

  initRevenueExpensesChart() {
    const ctx = document.getElementById('revenue-expenses-chart').getContext('2d');
    this.data.charts.revenueExpenses = new Chart(ctx, {
      type: 'line',
      data: {
        labels: ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'],
        datasets: [
          {
            label: 'الإيرادات',
            data: [3000000, 3200000, 3500000, 3800000, 4000000, 4200000, 4500000, 4800000, 5000000, 5200000, 5500000, 5800000],
            borderColor: '#059669',
            backgroundColor: 'rgba(5, 150, 105, 0.1)',
            fill: true
          },
          {
            label: 'المصروفات',
            data: [2000000, 2100000, 2200000, 2300000, 2400000, 2500000, 2600000, 2700000, 2800000, 2900000, 3000000, 3100000],
            borderColor: '#dc2626',
            backgroundColor: 'rgba(220, 38, 38, 0.1)',
            fill: true
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          legend: {
            position: 'top',
          }
        }
      }
    });
  },

  initExpensesDistributionChart() {
    const ctx = document.getElementById('expenses-distribution-chart').getContext('2d');
    const expensesByCategory = this.data.expenses.reduce((acc, e) => {
      acc[e.category] = (acc[e.category] || 0) + e.amount;
      return acc;
    }, {});

    this.data.charts.expensesDistribution = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: Object.keys(expensesByCategory).map(c => this.getCategoryLabel(c)),
        datasets: [{
          data: Object.values(expensesByCategory),
          backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: {
            position: 'bottom',
          }
        }
      }
    });
  },

  initYearlyComparisonChart() {
    const ctx = document.getElementById('yearly-comparison-chart').getContext('2d');
    this.data.charts.yearlyComparison = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['2024', '2025', '2026'],
        datasets: [
          {
            label: 'الإيرادات',
            data: [45000000, 50000000, 58000000],
            backgroundColor: '#059669'
          },
          {
            label: 'المصروفات',
            data: [30000000, 32000000, 35000000],
            backgroundColor: '#dc2626'
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          legend: {
            position: 'top',
          }
        }
      }
    });
  },

  initCollectionStatusChart() {
    const ctx = document.getElementById('collection-status-chart').getContext('2d');
    const statusCounts = this.data.fees.reduce((acc, f) => {
      acc[f.status] = (acc[f.status] || 0) + 1;
      return acc;
    }, {});

    this.data.charts.collectionStatus = new Chart(ctx, {
      type: 'pie',
      data: {
        labels: Object.keys(statusCounts).map(s => this.getStatusLabel(s)),
        datasets: [{
          data: Object.values(statusCounts),
          backgroundColor: ['#059669', '#f59e0b', '#dc2626']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: {
            position: 'bottom',
          }
        }
      }
    });
  },

  updateCharts() {
    if (this.data.charts.expensesDistribution) {
      const expensesByCategory = this.data.expenses.reduce((acc, e) => {
        acc[e.category] = (acc[e.category] || 0) + e.amount;
        return acc;
      }, {});
      this.data.charts.expensesDistribution.data.labels = Object.keys(expensesByCategory).map(c => this.getCategoryLabel(c));
      this.data.charts.expensesDistribution.data.datasets[0].data = Object.values(expensesByCategory);
      this.data.charts.expensesDistribution.update();
    }

    if (this.data.charts.collectionStatus) {
      const statusCounts = this.data.fees.reduce((acc, f) => {
        acc[f.status] = (acc[f.status] || 0) + 1;
        return acc;
      }, {});
      this.data.charts.collectionStatus.data.labels = Object.keys(statusCounts).map(s => this.getStatusLabel(s));
      this.data.charts.collectionStatus.data.datasets[0].data = Object.values(statusCounts);
      this.data.charts.collectionStatus.update();
    }
  },

  // View methods
  viewFee(id) {
    const fee = this.data.fees.find(f => f.id === id);
    const student = this.data.students.find(s => s.id === fee.studentId);
    if (fee && student) {
      alert(`الطالب: ${student.name}\nالمبلغ الإجمالي: ${this.formatCurrency(fee.totalAmount)}\nالمدفوع: ${this.formatCurrency(fee.paidAmount)}\nالمتبقي: ${this.formatCurrency(fee.totalAmount - fee.paidAmount)}\nالحالة: ${this.getStatusLabel(fee.status)}`);
    }
  },

  editFee(id) {
    Toast.show('سيتم تنفيذ تعديل الرسوم قريباً', 'info');
  },

  viewPayment(id) {
    const payment = this.data.payments.find(p => p.id === id);
    const student = this.data.students.find(s => s.id === payment.studentId);
    if (payment && student) {
      alert(`الطالب: ${student.name}\nالمبلغ: ${this.formatCurrency(payment.amount)}\nطريقة الدفع: ${this.getPaymentMethodLabel(payment.method)}\nالتاريخ: ${payment.date}\nالمرجع: ${payment.reference || '-'}`);
    }
  },

  // Label helpers
  getGradeLabel(grade) {
    const labels = {
      '1': 'الصف الأول',
      '2': 'الصف الثاني',
      '3': 'الصف الثالث',
      '4': 'الصف الرابع',
      '5': 'الصف الخامس',
      '6': 'الصف السادس'
    };
    return labels[grade] || grade;
  },

  getStatusLabel(status) {
    const labels = {
      paid: 'مدفوع',
      partial: 'جزئي',
      unpaid: 'غير مدفوع',
      pending: 'قيد الانتظار',
      overdue: 'متأخر'
    };
    return labels[status] || status;
  },

  getPaymentMethodLabel(method) {
    const labels = {
      cash: 'نقداً',
      card: 'بطاقة',
      bank: 'تحويل بنكي',
      check: 'شيك'
    };
    return labels[method] || method;
  },

  getCategoryLabel(category) {
    const labels = {
      salaries: 'الرواتب',
      utilities: 'المرافق',
      supplies: 'المستلزمات',
      maintenance: 'الصيانة',
      transport: 'النقل',
      other: 'أخرى'
    };
    return labels[category] || category;
  },

  getAlertIcon(type) {
    const icons = {
      overdue: '⚠️',
      warning: '⚡',
      info: 'ℹ️',
      success: '✅'
    };
    return icons[type] || 'ℹ️';
  },

  formatCurrency(amount) {
    return new Intl.NumberFormat('ar-IQ', { style: 'currency', currency: 'IQD' }).format(amount);
  }
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  FinanceEnhanced.init();
});
