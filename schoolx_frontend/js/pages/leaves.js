/* صفحة إدارة الإجازات */

const LeavesPage = {
  currentPage: 1,
  itemsPerPage: 10,

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadTeacherLeaves();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-request-leave')?.addEventListener('click', () => this.showRequestModal());
    document.getElementById('btn-leave-report')?.addEventListener('click', () => this.generateReport());

    document.getElementById('teacher-leave-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadTeacherLeaves(e.target.value);
    });

    document.getElementById('filter-leave-type')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadTeacherLeaves();
    });

    document.getElementById('filter-leave-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadTeacherLeaves();
    });

    document.getElementById('student-leave-search')?.addEventListener('input', (e) => {
      this.currentPage = 1;
      this.loadStudentLeaves(e.target.value);
    });

    document.getElementById('filter-student-grade')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadStudentLeaves();
    });

    document.getElementById('filter-student-leave-status')?.addEventListener('change', () => {
      this.currentPage = 1;
      this.loadStudentLeaves();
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

        if (tabId === 'leave-balance') {
          this.loadLeaveBalance();
        }
      });
    });
  },

  loadStats() {
    const stats = LeavesData.getStats();
    document.getElementById('stat-pending').textContent = stats.pending;
    document.getElementById('stat-approved').textContent = stats.approved;
    document.getElementById('stat-rejected').textContent = stats.rejected;
    document.getElementById('stat-onleave').textContent = stats.onLeave;
  },

  loadTeacherLeaves(search = '') {
    let leaves = LeavesData.getTeacherLeaves();

    const typeFilter = document.getElementById('filter-leave-type')?.value;
    const statusFilter = document.getElementById('filter-leave-status')?.value;

    if (typeFilter) {
      leaves = leaves.filter(l => l.type === typeFilter);
    }
    if (statusFilter) {
      leaves = leaves.filter(l => l.status === statusFilter);
    }
    if (search) {
      leaves = leaves.filter(l =>
        l.teacherName.toLowerCase().includes(search.toLowerCase()) ||
        l.reason.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderTeacherLeaves(leaves);
  },

  renderTeacherLeaves(leaves) {
    const tbody = document.getElementById('teacher-leaves-tbody');
    const emptyState = document.getElementById('teacher-leaves-empty');

    if (leaves.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = leaves.map(leave => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(leave.teacherName)}</div>
        </td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getTypeBadgeClass(leave.type))}">${Utils.escapeHtml(this.getTypeLabel(leave.type))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.fromDate))}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.toDate))}</td>
        <td>${Utils.escapeHtml(leave.days)}</td>
        <td>${Utils.escapeHtml(leave.reason)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(leave.status))}">${Utils.escapeHtml(this.getStatusLabel(leave.status))}</span></td>
        <td>
          <div class="table-actions">
            ${leave.status === 'pending' ? `
              <button class="btn btn--icon btn--sm" onclick="LeavesPage.approveLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('leaves.approve')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
              </button>
              <button class="btn btn--icon btn--sm" onclick="LeavesPage.rejectLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('leaves.reject')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            ` : ''}
            <button class="btn btn--icon btn--sm" onclick="LeavesPage.viewLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadStudentLeaves(search = '') {
    let leaves = LeavesData.getStudentLeaves();

    const gradeFilter = document.getElementById('filter-student-grade')?.value;
    const statusFilter = document.getElementById('filter-student-leave-status')?.value;

    if (gradeFilter) {
      leaves = leaves.filter(l => l.grade === gradeFilter);
    }
    if (statusFilter) {
      leaves = leaves.filter(l => l.status === statusFilter);
    }
    if (search) {
      leaves = leaves.filter(l =>
        l.studentName.toLowerCase().includes(search.toLowerCase()) ||
        l.reason.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderStudentLeaves(leaves);
  },

  renderStudentLeaves(leaves) {
    const tbody = document.getElementById('student-leaves-tbody');
    const emptyState = document.getElementById('student-leaves-empty');

    if (leaves.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = leaves.map(leave => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(leave.studentName)}</div>
        </td>
        <td>${Utils.escapeHtml(leave.grade)}-${Utils.escapeHtml(Utils.sectionLabel(leave.section))}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.fromDate))}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(leave.toDate))}</td>
        <td>${Utils.escapeHtml(leave.days)}</td>
        <td>${Utils.escapeHtml(leave.reason)}</td>
        <td><span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(leave.status))}">${Utils.escapeHtml(this.getStatusLabel(leave.status))}</span></td>
        <td>
          <div class="table-actions">
            ${leave.status === 'pending' ? `
              <button class="btn btn--icon btn--sm" onclick="LeavesPage.approveLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('leaves.approve')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
              </button>
              <button class="btn btn--icon btn--sm" onclick="LeavesPage.rejectLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('leaves.reject')}">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            ` : ''}
            <button class="btn btn--icon btn--sm" onclick="LeavesPage.viewLeave(${Utils.jsArg(leave.id)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadLeaveBalance() {
    const balance = LeavesData.getLeaveBalance();
    const tbody = document.getElementById('leave-balance-tbody');

    tbody.innerHTML = balance.map(b => {
      const totalUsed = b.annual.used + b.sick.used + b.personal.used;
      const totalRemaining = (b.annual.total + b.sick.total + b.personal.total) - totalUsed;

      return `
        <tr>
          <td>
            <div class="table-cell-primary">${Utils.escapeHtml(b.teacherName)}</div>
          </td>
          <td>${Utils.escapeHtml(b.annual.used)} / ${Utils.escapeHtml(b.annual.total)}</td>
          <td>${Utils.escapeHtml(b.sick.used)} / ${Utils.escapeHtml(b.sick.total)}</td>
          <td>${Utils.escapeHtml(b.personal.used)} / ${Utils.escapeHtml(b.personal.total)}</td>
          <td>${Utils.escapeHtml(totalUsed)}</td>
          <td><span class="text-success">${Utils.escapeHtml(totalRemaining)}</span></td>
        </tr>
      `;
    }).join('');
  },

  showRequestModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('leaves.newLeave')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="leave-request-form">
          <div class="form-group">
            <label class="form-label">نوع الطلب</label>
            <select name="requestType" class="form-select" required>
              <option value="teacher">إجازة معلم</option>
              <option value="student">إجازة طالب</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('leaves.leaveType')}</label>
            <select name="leaveType" class="form-select" required>
              <option value="annual">${I18n.t('leaves.annual')}</option>
              <option value="sick">${I18n.t('leaves.sick')}</option>
              <option value="emergency">${I18n.t('leaves.emergency')}</option>
              <option value="personal">${I18n.t('leaves.personal')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">الشخص</label>
            <select name="personId" class="form-select" required>
              <option value="1">سارة محمد</option>
              <option value="2">علي حسن</option>
              <option value="3">فاطمة الزهراء</option>
              <option value="4">عمر خالد</option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">${I18n.t('leaves.fromDate')}</label>
              <input type="date" name="fromDate" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">${I18n.t('leaves.toDate')}</label>
              <input type="date" name="toDate" class="form-input" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('leaves.reason')}</label>
            <textarea name="reason" class="form-textarea" rows="3" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="LeavesPage.submitLeaveRequest()">${I18n.t('common.submit')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitLeaveRequest() {
    const form = document.getElementById('leave-request-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const requestType = formData.get('requestType');
    const leaveData = {
      teacherId: parseInt(formData.get('personId')),
      teacherName: document.querySelector('select[name="personId"] option:checked').text,
      type: formData.get('leaveType'),
      fromDate: formData.get('fromDate'),
      toDate: formData.get('toDate'),
      reason: formData.get('reason'),
      days: this.calculateDays(formData.get('fromDate'), formData.get('toDate'))
    };

    if (requestType === 'teacher') {
      LeavesData.addTeacherLeave(leaveData);
      this.loadTeacherLeaves();
    } else {
      const studentData = {
        ...leaveData,
        studentId: leaveData.teacherId,
        studentName: leaveData.teacherName,
        grade: '10',
        section: 'أ'
      };
      delete studentData.teacherId;
      delete studentData.teacherName;
      LeavesData.addStudentLeave(studentData);
      this.loadStudentLeaves();
    }

    this.loadStats();
    Modal.close();
    Toast.show(I18n.t('leaves.leaveApplied'), 'success');
  },

  calculateDays(from, to) {
    const fromDate = new Date(from);
    const toDate = new Date(to);
    const diffTime = Math.abs(toDate - fromDate);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24)) + 1;
    return diffDays;
  },

  approveLeave(id) {
    const auth = Utils.storage.get('auth');
    LeavesData.updateLeaveStatus(id, 'approved', auth?.name || 'المدير');
    this.loadTeacherLeaves();
    this.loadStudentLeaves();
    this.loadStats();
    Toast.show(I18n.t('leaves.approvedSuccess'), 'success');
  },

  rejectLeave(id) {
    const auth = Utils.storage.get('auth');
    LeavesData.updateLeaveStatus(id, 'rejected', auth?.name || 'المدير');
    this.loadTeacherLeaves();
    this.loadStudentLeaves();
    this.loadStats();
    Toast.show(I18n.t('leaves.rejectedSuccess'), 'warning');
  },

  viewLeave(id) {
    const leave = LeavesData.getTeacherLeaves().find(l => l.id === id) ||
                  LeavesData.getStudentLeaves().find(l => l.id === id);

    if (!leave) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">تفاصيل الإجازة</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">الشخص:</span>
          <span class="detail-value">${Utils.escapeHtml(leave.teacherName || leave.studentName)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.leaveType')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getTypeLabel(leave.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.fromDate')}:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(leave.fromDate))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.toDate')}:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(leave.toDate))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.days')}:</span>
          <span class="detail-value">${Utils.escapeHtml(leave.days)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.reason')}:</span>
          <span class="detail-value">${Utils.escapeHtml(leave.reason)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">${I18n.t('leaves.status')}:</span>
          <span class="badge badge--${Utils.escapeHtml(this.getStatusBadgeClass(leave.status))}">${Utils.escapeHtml(this.getStatusLabel(leave.status))}</span>
        </div>
        ${leave.approvedBy ? `
          <div class="detail-row">
            <span class="detail-label">الموافِق:</span>
            <span class="detail-value">${Utils.escapeHtml(leave.approvedBy)}</span>
          </div>
        ` : ''}
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  generateReport() {
    Toast.show('تم إنشاء تقرير الإجازات', 'success');
  },

  getTypeLabel(type) {
    const labels = {
      annual: I18n.t('leaves.annual'),
      sick: I18n.t('leaves.sick'),
      emergency: I18n.t('leaves.emergency'),
      personal: I18n.t('leaves.personal')
    };
    return labels[type] || type;
  },

  getTypeBadgeClass(type) {
    const classes = {
      annual: 'info',
      sick: 'warning',
      emergency: 'danger',
      personal: 'secondary'
    };
    return classes[type] || 'secondary';
  },

  getStatusLabel(status) {
    const labels = {
      pending: I18n.t('leaves.pending'),
      approved: I18n.t('leaves.approved'),
      rejected: I18n.t('leaves.rejected')
    };
    return labels[status] || status;
  },

  getStatusBadgeClass(status) {
    const classes = {
      pending: 'warning',
      approved: 'success',
      rejected: 'danger'
    };
    return classes[status] || 'secondary';
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    LeavesPage.init();
    I18n.apply();
  }
});
