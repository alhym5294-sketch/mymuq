/* نظام الموارد البشرية */
const HRManagement = {
  employees: [],
  attendance: [],
  leaveRequests: [],
  payroll: [],

  init() {
    this.loadEmployees();
    this.loadAttendance();
    this.loadLeaveRequests();
    this.loadPayroll();
    this.bindEvents();
    this.renderStats();
    this.renderEmployees();
    this.renderAttendance();
    this.renderLeaveRequests();
    this.renderPayroll();
    this.initTabs();
  },

  initTabs() {
    const tabs = document.querySelectorAll('.tab__button');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        const tabId = tab.dataset.tab;
        document.querySelectorAll('.tab__button').forEach(t => t.classList.remove('tab__button--active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('tab-content--active'));
        tab.classList.add('tab__button--active');
        document.getElementById(tabId)?.classList.add('tab-content--active');
      });
    });
  },

  loadEmployees() {
    const stored = localStorage.getItem('hr_employees');
    this.employees = stored ? JSON.parse(stored) : this.getDefaultEmployees();
  },

  getDefaultEmployees() {
    return [
      { id: 'emp_1', name: 'محمد أحمد', position: 'معلم رياضيات', department: 'التعليم', salary: 1500000, startDate: '2020-09-01', status: 'active' },
      { id: 'emp_2', name: 'فاطمة علي', position: 'معلمة علوم', department: 'التعليم', salary: 1400000, startDate: '2019-09-01', status: 'active' },
      { id: 'emp_3', name: 'حسن كريم', position: 'محاسب', department: 'المالية', salary: 1200000, startDate: '2021-03-01', status: 'active' }
    ];
  },

  loadAttendance() {
    const stored = localStorage.getItem('hr_attendance');
    this.attendance = stored ? JSON.parse(stored) : [];
  },

  loadLeaveRequests() {
    const stored = localStorage.getItem('hr_leave_requests');
    this.leaveRequests = stored ? JSON.parse(stored) : [];
  },

  loadPayroll() {
    const stored = localStorage.getItem('hr_payroll');
    this.payroll = stored ? JSON.parse(stored) : [];
  },

  bindEvents() {
    document.getElementById('btn-add-employee')?.addEventListener('click', () => this.showAddEmployeeModal());
    document.getElementById('btn-add-attendance')?.addEventListener('click', () => this.showAddAttendanceModal());
    document.getElementById('btn-request-leave')?.addEventListener('click', () => this.showLeaveRequestModal());
    document.getElementById('btn-generate-payroll')?.addEventListener('click', () => this.generatePayroll());
    document.getElementById('employee-search')?.addEventListener('input', (e) => this.renderEmployees(e.target.value));
  },

  renderStats() {
    const totalEmployees = this.employees.length;
    const activeEmployees = this.employees.filter(e => e.status === 'active').length;
    const totalSalary = this.employees.reduce((sum, e) => sum + e.salary, 0);
    const pendingLeaves = this.leaveRequests.filter(l => l.status === 'pending').length;

    document.getElementById('stat-total-employees').textContent = totalEmployees;
    document.getElementById('stat-active-employees').textContent = activeEmployees;
    document.getElementById('stat-total-salary').textContent = totalSalary.toLocaleString() + ' د.ع';
    document.getElementById('stat-pending-leaves').textContent = pendingLeaves;
  },

  renderEmployees(searchQuery = '') {
    const tbody = document.getElementById('employees-tbody');
    const emptyState = document.getElementById('employees-empty');

    let employees = [...this.employees];

    if (searchQuery) {
      employees = employees.filter(e => e.name.includes(searchQuery) || e.position.includes(searchQuery));
    }

    if (employees.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = employees.map(e => `
      <tr>
        <td>${Utils.escapeHtml(e.name)}</td>
        <td>${Utils.escapeHtml(e.position)}</td>
        <td>${Utils.escapeHtml(e.department)}</td>
        <td>${Utils.escapeHtml(e.salary.toLocaleString())} د.ع</td>
        <td>${Utils.escapeHtml(e.startDate)}</td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(e.status === 'active' ? 'success' : 'danger')}">
            ${Utils.escapeHtml(e.status === 'active' ? 'نشط' : 'غير نشط')}
          </span>
        </td>
        <td>
          <button class="btn btn--link btn--sm" onclick="HRManagement.viewEmployee(${Utils.jsArg(e.id)})">عرض</button>
          <button class="btn btn--link btn--sm" onclick="HRManagement.editEmployee(${Utils.jsArg(e.id)})">تعديل</button>
          <button class="btn btn--link btn--sm" onclick="HRManagement.deleteEmployee(${Utils.jsArg(e.id)})">حذف</button>
        </td>
      </tr>
    `).join('');
  },

  renderAttendance() {
    const tbody = document.getElementById('attendance-tbody');
    if (!tbody) return;

    const today = new Date().toISOString().split('T')[0];
    const todayAttendance = this.attendance.filter(a => a.date === today);

    if (todayAttendance.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">لا توجد سجلات حضور لهذا اليوم</td></tr>';
      return;
    }

    tbody.innerHTML = todayAttendance.map(a => `
      <tr>
        <td>${Utils.escapeHtml(this.getEmployeeName(a.employeeId))}</td>
        <td>${Utils.escapeHtml(a.date)}</td>
        <td>${Utils.escapeHtml(a.checkIn)}</td>
        <td>${Utils.escapeHtml(a.checkOut || '-')}</td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(a.status === 'present' ? 'success' : 'danger')}">
            ${Utils.escapeHtml(a.status === 'present' ? 'حاضر' : 'غائب')}
          </span>
        </td>
      </tr>
    `).join('');
  },

  renderLeaveRequests() {
    const tbody = document.getElementById('leave-tbody');
    if (!tbody) return;

    tbody.innerHTML = this.leaveRequests.slice(-10).reverse().map(l => `
      <tr>
        <td>${Utils.escapeHtml(this.getEmployeeName(l.employeeId))}</td>
        <td>${Utils.escapeHtml(this.getLeaveTypeLabel(l.type))}</td>
        <td>${Utils.escapeHtml(l.startDate)}</td>
        <td>${Utils.escapeHtml(l.endDate)}</td>
        <td>${Utils.escapeHtml(l.days)} يوم</td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(l.status === 'approved' ? 'success' : l.status === 'rejected' ? 'danger' : 'warning')}">
            ${Utils.escapeHtml(this.getLeaveStatusLabel(l.status))}
          </span>
        </td>
        <td>
          <button class="btn btn--link btn--sm" onclick="HRManagement.approveLeave(${Utils.jsArg(l.id)})">موافقة</button>
          <button class="btn btn--link btn--sm" onclick="HRManagement.rejectLeave(${Utils.jsArg(l.id)})">رفض</button>
        </td>
      </tr>
    `).join('');
  },

  renderPayroll() {
    const tbody = document.getElementById('payroll-tbody');
    if (!tbody) return;

    if (this.payroll.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">لا توجد كشوف رواتب</td></tr>';
      return;
    }

    tbody.innerHTML = this.payroll.slice(-5).reverse().map(p => `
      <tr>
        <td>${Utils.escapeHtml(this.getEmployeeName(p.employeeId))}</td>
        <td>${Utils.escapeHtml(p.month)}/${Utils.escapeHtml(p.year)}</td>
        <td>${Utils.escapeHtml(p.gross.toLocaleString())} د.ع</td>
        <td>${Utils.escapeHtml(p.totalDeductions.toLocaleString())} د.ع</td>
        <td>${Utils.escapeHtml(p.net.toLocaleString())} د.ع</td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(p.status === 'paid' ? 'success' : 'warning')}">
            ${Utils.escapeHtml(p.status === 'paid' ? 'مدفوع' : 'قيد المراجعة')}
          </span>
        </td>
      </tr>
    `).join('');
  },

  getEmployeeName(id) {
    const employee = this.employees.find(e => e.id === id);
    return employee ? employee.name : id;
  },

  getLeaveTypeLabel(type) {
    const labels = { annual: 'سنوية', sick: 'مرضية', emergency: 'طارئة', unpaid: 'بدون راتب' };
    return labels[type] || type;
  },

  getLeaveStatusLabel(status) {
    const labels = { pending: 'قيد الانتظار', approved: 'موافق عليه', rejected: 'مرفوض' };
    return labels[status] || status;
  },

  showAddEmployeeModal() {
    Toast.show('إضافة موظف قيد التطوير', 'info');
  },

  showAddAttendanceModal() {
    Toast.show('تسجيل حضور قيد التطوير', 'info');
  },

  showLeaveRequestModal() {
    Toast.show('طلب إجازة قيد التطوير', 'info');
  },

  generatePayroll() {
    Toast.show('إنشاء كشف الرواتب قيد التطوير', 'info');
  },

  viewEmployee(id) {
    const employee = this.employees.find(e => e.id === id);
    if (!employee) return;
    Toast.show(`عرض تفاصيل ${employee.name}`, 'info');
  },

  editEmployee(id) {
    Toast.show('تعديل الموظف قيد التطوير', 'info');
  },

  deleteEmployee(id) {
    if (!confirm('هل أنت متأكد من حذف هذا الموظف؟')) return;
    this.employees = this.employees.filter(e => e.id !== id);
    localStorage.setItem('hr_employees', JSON.stringify(this.employees));
    this.renderStats();
    this.renderEmployees();
    Toast.show('تم حذف الموظف', 'success');
  },

  approveLeave(id) {
    const leave = this.leaveRequests.find(l => l.id === id);
    if (!leave) return;
    leave.status = 'approved';
    localStorage.setItem('hr_leave_requests', JSON.stringify(this.leaveRequests));
    this.renderStats();
    this.renderLeaveRequests();
    Toast.show('تمت الموافقة على طلب الإجازة', 'success');
  },

  rejectLeave(id) {
    const leave = this.leaveRequests.find(l => l.id === id);
    if (!leave) return;
    leave.status = 'rejected';
    localStorage.setItem('hr_leave_requests', JSON.stringify(this.leaveRequests));
    this.renderLeaveRequests();
    Toast.show('تم رفض طلب الإجازة', 'info');
  },

  saveEmployees() {
    localStorage.setItem('hr_employees', JSON.stringify(this.employees));
  },

  saveAttendance() {
    localStorage.setItem('hr_attendance', JSON.stringify(this.attendance));
  },

  saveLeaveRequests() {
    localStorage.setItem('hr_leave_requests', JSON.stringify(this.leaveRequests));
  },

  savePayroll() {
    localStorage.setItem('hr_payroll', JSON.stringify(this.payroll));
  }
};
