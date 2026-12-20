/* صفحة حضور الموظفين */

const HrAttendancePage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadDailyAttendance();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-mark-attendance')?.addEventListener('click', () => this.showMarkAttendanceModal());
    document.getElementById('btn-report')?.addEventListener('click', () => this.generateReport());

    document.getElementById('attendance-date')?.addEventListener('change', () => {
      this.loadDailyAttendance();
    });

    document.getElementById('filter-department')?.addEventListener('change', () => {
      this.loadDailyAttendance();
    });

    document.getElementById('month-select')?.addEventListener('change', () => {
      this.loadMonthlyAttendance();
    });

    document.getElementById('filter-employee')?.addEventListener('change', () => {
      this.loadMonthlyAttendance();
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
          this.loadMonthlyAttendance();
        } else if (tabId === 'records') {
          this.loadAttendanceRecords();
        } else if (tabId === 'leaves') {
          this.loadLeaveRequests();
        }
      });
    });
  },

  loadStats() {
    const stats = HrAttendanceData.getStats();
    document.getElementById('stat-present').textContent = stats.present;
    document.getElementById('stat-absent').textContent = stats.absent;
    document.getElementById('stat-late').textContent = stats.late;
    document.getElementById('stat-rate').textContent = stats.rate + '%';
  },

  loadDailyAttendance() {
    let attendance = HrAttendanceData.getDailyAttendance();

    const departmentFilter = document.getElementById('filter-department')?.value;
    const dateFilter = document.getElementById('attendance-date')?.value;

    if (departmentFilter) {
      attendance = attendance.filter(a => a.department === departmentFilter);
    }
    if (dateFilter) {
      attendance = attendance.filter(a => a.date === dateFilter);
    }

    this.renderDailyAttendance(attendance);
  },

  renderDailyAttendance(attendance) {
    const tbody = document.getElementById('daily-tbody');
    const emptyState = document.getElementById('daily-empty');

    if (attendance.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = attendance.map(att => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(att.employeeName)}</div>
          <div class="text-muted">${Utils.escapeHtml(att.position)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getDepartmentBadgeClass(att.department))}">${Utils.escapeHtml(this.getDepartmentLabel(att.department))}</span></td>
        <td>${Utils.escapeHtml(att.checkIn || '-')}</td>
        <td>${Utils.escapeHtml(att.checkOut || '-')}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(att.status))}">${Utils.escapeHtml(this.getStatusLabel(att.status))}</span></td>
        <td>${Utils.escapeHtml(att.workingHours > 0 ? att.workingHours.toFixed(2) + ' ساعة' : '-')}</td>
        <td>
          <div class="table-actions">
            ${att.status === 'present' && !att.checkOut ? `
              <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.checkOut(${Utils.jsArg(att.id)})" title="تسجيل انصراف">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
              </button>
            ` : ''}
            <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.viewAttendance(${Utils.jsArg(att.id)})" title="عرض">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadMonthlyAttendance() {
    const attendance = HrAttendanceData.getMonthlyAttendance();
    const tbody = document.getElementById('monthly-tbody');

    tbody.innerHTML = attendance.map(att => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(att.employeeName)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getDepartmentBadgeClass(att.department))}">${Utils.escapeHtml(this.getDepartmentLabel(att.department))}</span></td>
        <td><span class="text-success">${Utils.escapeHtml(att.daysPresent)}</span></td>
        <td><span class="text-danger">${Utils.escapeHtml(att.daysAbsent)}</span></td>
        <td><span class="text-warning">${Utils.escapeHtml(att.daysLate)}</span></td>
        <td>
          <div class="progress-bar" style="width: 100px; height: 8px; background: var(--color-bg-subtle); border-radius: 4px; overflow: hidden;">
            <div style="width: ${Utils.escapeHtml(att.attendanceRate)}%; height: 100%; background: var(--color-primary);"></div>
          </div>
          <span class="text-muted" style="font-size: 0.75rem;">${Utils.escapeHtml(att.attendanceRate)}%</span>
        </td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.viewMonthlyDetails(${Utils.jsArg(att.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadAttendanceRecords() {
    const records = HrAttendanceData.getAttendanceRecords();
    const tbody = document.getElementById('records-tbody');

    tbody.innerHTML = records.map(record => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(Utils.formatDate(record.date))}</div>
        </td>
        <td>${Utils.escapeHtml(record.totalEmployees)}</td>
        <td><span class="text-success">${Utils.escapeHtml(record.present)}</span></td>
        <td><span class="text-danger">${Utils.escapeHtml(record.absent)}</span></td>
        <td><span class="text-warning">${Utils.escapeHtml(record.late)}</span></td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.viewRecordDetails(${Utils.jsArg(record.id)})" title="عرض التفاصيل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadLeaveRequests() {
    const leaves = HrAttendanceData.getLeaveRequests();
    const tbody = document.getElementById('leaves-tbody');

    tbody.innerHTML = leaves.map(leave => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(leave.employeeName)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getLeaveTypeBadgeClass(leave.type))}">${Utils.escapeHtml(this.getLeaveTypeLabel(leave.type))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.fromDate))}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.toDate))}</td>
        <td>${Utils.escapeHtml(leave.days)}</td>
        <td>${Utils.escapeHtml(leave.reason)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(leave.status))}">${Utils.escapeHtml(this.getStatusLabel(leave.status))}</span></td>
        <td>
          <div class="table-actions">
            ${leave.status === 'pending' ? `
              <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.approveLeave(${Utils.jsArg(leave.id)})" title="موافقة">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
              </button>
              <button class="btn btn--icon btn--sm" onclick="HrAttendancePage.rejectLeave(${Utils.jsArg(leave.id)})" title="رفض">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            ` : ''}
          </div>
        </td>
      </tr>
    `).join('');
  },

  showMarkAttendanceModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تسجيل الحضور</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="mark-attendance-form">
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
            <label class="form-label">التاريخ</label>
            <input type="date" name="date" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">وقت الحضور</label>
            <input type="time" name="checkIn" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">الحالة</label>
            <select name="status" class="form-select" required>
              <option value="present">حاضر</option>
              <option value="late">متأخر</option>
              <option value="absent">غائب</option>
            </select>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>إلغاء</button>
        <button class="btn btn--primary" onclick="HrAttendancePage.submitAttendance()">تسجيل</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitAttendance() {
    const form = document.getElementById('mark-attendance-form');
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

    const attendanceData = {
      employeeId: employeeId,
      employeeName: employees[employeeId].name,
      department: employees[employeeId].department,
      position: employees[employeeId].position,
      date: formData.get('date'),
      checkIn: formData.get('checkIn'),
      status: formData.get('status')
    };

    HrAttendanceData.markAttendance(attendanceData);
    Toast.show('تم تسجيل الحضور بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadDailyAttendance();
  },

  checkOut(id) {
    const now = new Date();
    const checkOutTime = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
    HrAttendanceData.updateCheckOut(id, checkOutTime);
    Toast.show('تم تسجيل الانصراف', 'success');
    this.loadDailyAttendance();
  },

  viewAttendance(id) {
    Toast.show('عرض تفاصيل الحضور', 'info');
  },

  viewMonthlyDetails(id) {
    Toast.show('عرض تفاصيل الحضور الشهري', 'info');
  },

  viewRecordDetails(id) {
    Toast.show('عرض تفاصيل السجل', 'info');
  },

  approveLeave(id) {
    HrAttendanceData.approveLeave(id);
    Toast.show('تمت الموافقة على الإجازة', 'success');
    this.loadLeaveRequests();
  },

  rejectLeave(id) {
    HrAttendanceData.rejectLeave(id);
    Toast.show('تم رفض الإجازة', 'warning');
    this.loadLeaveRequests();
  },

  generateReport() {
    Toast.show('جاري إنشاء تقرير الحضور...', 'info');
  },

  getStatusLabel(status) {
    const labels = {
      present: 'حاضر',
      absent: 'غائب',
      late: 'متأخر',
      approved: 'موافق عليه',
      rejected: 'مرفوض',
      pending: 'قيد الانتظار'
    };
    return labels[status] || status;
  },

  getStatusBadgeClass(status) {
    const classes = {
      present: 'success',
      absent: 'danger',
      late: 'warning',
      approved: 'success',
      rejected: 'danger',
      pending: 'warning'
    };
    return classes[status] || 'secondary';
  },

  getLeaveTypeLabel(type) {
    const labels = {
      sick: 'مرضي',
      annual: 'سنوي',
      emergency: 'طارئ',
      personal: 'شخصي'
    };
    return labels[type] || type;
  },

  getLeaveTypeBadgeClass(type) {
    const classes = {
      sick: 'warning',
      annual: 'info',
      emergency: 'danger',
      personal: 'secondary'
    };
    return classes[type] || 'secondary';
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
    HrAttendancePage.init();
    I18n.apply();
  }
});
