/* نظام إدارة المرافق والصيانة */
const FacilitiesMaintenance = {
  facilities: [],
  maintenanceRequests: [],
  maintenanceSchedule: [],
  inventory: [],

  init() {
    this.loadFacilities();
    this.loadMaintenanceRequests();
    this.loadMaintenanceSchedule();
    this.loadInventory();
    this.bindEvents();
    this.renderStats();
    this.renderFacilities();
    this.renderMaintenanceRequests();
    this.renderMaintenanceSchedule();
    this.renderInventory();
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

  loadFacilities() {
    const stored = localStorage.getItem('facilities_list');
    this.facilities = stored ? JSON.parse(stored) : this.getDefaultFacilities();
  },

  getDefaultFacilities() {
    return [
      { id: 'fac_1', name: 'فصل 101', type: 'classroom', location: 'الطابق الأول', capacity: 30, status: 'excellent', lastMaintenance: '2026-10-01', nextMaintenance: '2026-12-01', responsible: 'أحمد علي' },
      { id: 'fac_2', name: 'مختبر العلوم', type: 'lab', location: 'الطابق الثاني', capacity: 25, status: 'good', lastMaintenance: '2026-09-15', nextMaintenance: '2026-11-15', responsible: 'فاطمة حسن' },
      { id: 'fac_3', name: 'المكتبة', type: 'library', location: 'الطابق الثالث', capacity: 50, status: 'excellent', lastMaintenance: '2026-10-10', nextMaintenance: '2027-01-10', responsible: 'محمد كريم' }
    ];
  },

  loadMaintenanceRequests() {
    const stored = localStorage.getItem('maintenance_requests');
    this.maintenanceRequests = stored ? JSON.parse(stored) : this.getDefaultRequests();
  },

  getDefaultRequests() {
    return [
      { id: 'req_1', facilityId: 'fac_1', problem: 'إصلاح مكيف الهواء', priority: 'high', status: 'pending', date: '2026-10-28', technician: '-' }
    ];
  },

  loadMaintenanceSchedule() {
    const stored = localStorage.getItem('maintenance_schedule');
    this.maintenanceSchedule = stored ? JSON.parse(stored) : [];
  },

  loadInventory() {
    const stored = localStorage.getItem('maintenance_inventory');
    this.inventory = stored ? JSON.parse(stored) : this.getDefaultInventory();
  },

  getDefaultInventory() {
    return [
      { id: 'inv_1', name: 'لمبة LED', quantity: 50, minStock: 20 },
      { id: 'inv_2', name: 'فلتر الهواء', quantity: 10, minStock: 5 }
    ];
  },

  bindEvents() {
    document.getElementById('btn-create-request')?.addEventListener('click', () => this.showCreateRequestModal());
    document.getElementById('btn-schedule-maintenance')?.addEventListener('click', () => this.showScheduleModal());
    document.getElementById('btn-add-inventory')?.addEventListener('click', () => this.showAddInventoryModal());
    document.getElementById('btn-export')?.addEventListener('click', () => this.exportReport());
    document.getElementById('facility-search')?.addEventListener('input', (e) => this.renderFacilities());
    document.getElementById('filter-facility-type')?.addEventListener('change', () => this.renderFacilities());
    document.getElementById('filter-condition')?.addEventListener('change', () => this.renderFacilities());
    document.getElementById('request-search')?.addEventListener('input', () => this.renderMaintenanceRequests());
    document.getElementById('filter-request-status')?.addEventListener('change', () => this.renderMaintenanceRequests());
    document.getElementById('filter-priority')?.addEventListener('change', () => this.renderMaintenanceRequests());
    document.getElementById('schedule-search')?.addEventListener('input', () => this.renderMaintenanceSchedule());
    document.getElementById('filter-schedule-status')?.addEventListener('change', () => this.renderMaintenanceSchedule());
  },

  renderStats() {
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('stat-total-facilities', this.facilities.length);
    set('stat-requests', this.maintenanceRequests.filter(r => r.status === 'pending').length);
    set('stat-in-progress', this.maintenanceRequests.filter(r => r.status === 'in-progress').length);
    set('stat-completed', this.maintenanceRequests.filter(r => r.status === 'completed').length);
    set('stat-high-priority', this.maintenanceRequests.filter(r => r.priority === 'high').length);
    set('stat-low-stock', this.inventory.filter(i => i.quantity <= i.minStock).length);
  },

  renderFacilities() {
    const tbody = document.getElementById('facilities-table-body');
    if (!tbody) return;

    const search = document.getElementById('facility-search')?.value.trim() || '';
    const typeFilter = document.getElementById('filter-facility-type')?.value || '';
    const statusFilter = document.getElementById('filter-condition')?.value || '';

    const facilities = this.facilities.filter(f => {
      const matchSearch = !search || f.name.includes(search) || (f.location || '').includes(search);
      const matchType = !typeFilter || f.type === typeFilter;
      const matchStatus = !statusFilter || f.status === statusFilter;
      return matchSearch && matchType && matchStatus;
    });

    if (facilities.length === 0) {
      tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;">لا توجد مرافق مطابقة</td></tr>';
      return;
    }

    tbody.innerHTML = facilities.map(f => `
      <tr>
        <td>${Utils.escapeHtml(f.name)}</td>
        <td>${Utils.escapeHtml(this.getTypeLabel(f.type))}</td>
        <td>${Utils.escapeHtml(f.location || '-')}</td>
        <td><span class="status-badge status-badge--${Utils.escapeHtml(f.status)}">${Utils.escapeHtml(this.getStatusLabel(f.status))}</span></td>
        <td>${Utils.escapeHtml(f.lastMaintenance || '-')}</td>
        <td>${Utils.escapeHtml(f.nextMaintenance || '-')}</td>
        <td>${Utils.escapeHtml(f.responsible || '-')}</td>
        <td>
          <button class="btn btn--link btn--sm" onclick="FacilitiesMaintenance.viewFacility(${Utils.jsArg(f.id)})">عرض</button>
          <button class="btn btn--link btn--sm" onclick="FacilitiesMaintenance.editFacility(${Utils.jsArg(f.id)})">تعديل</button>
        </td>
      </tr>
    `).join('');
  },

  renderMaintenanceRequests() {
    const tbody = document.getElementById('requests-table-body');
    if (!tbody) return;

    const search = document.getElementById('request-search')?.value.trim() || '';
    const statusFilter = document.getElementById('filter-request-status')?.value || '';
    const priorityFilter = document.getElementById('filter-priority')?.value || '';

    const requests = this.maintenanceRequests.filter(r => {
      const matchSearch = !search || r.id.includes(search) || (r.problem || '').includes(search);
      const matchStatus = !statusFilter || r.status === statusFilter;
      const matchPriority = !priorityFilter || r.priority === priorityFilter;
      return matchSearch && matchStatus && matchPriority;
    });

    if (requests.length === 0) {
      tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;">لا توجد طلبات مطابقة</td></tr>';
      return;
    }

    tbody.innerHTML = requests.map(r => `
      <tr>
        <td>${Utils.escapeHtml(r.id)}</td>
        <td>${Utils.escapeHtml(this.getFacilityName(r.facilityId))}</td>
        <td>${Utils.escapeHtml(r.problem)}</td>
        <td><span class="priority-badge priority-badge--${Utils.escapeHtml(r.priority)}">${Utils.escapeHtml(this.getPriorityLabel(r.priority))}</span></td>
        <td><span class="status-badge status-badge--${Utils.escapeHtml(r.status === 'in-progress' ? 'in_progress' : r.status)}">${Utils.escapeHtml(this.getRequestStatusLabel(r.status))}</span></td>
        <td>${Utils.escapeHtml(r.date)}</td>
        <td>${Utils.escapeHtml(r.technician || '-')}</td>
        <td>
          ${r.status === 'pending' ? `<button class="btn btn--link btn--sm" onclick="FacilitiesMaintenance.approveRequest(${Utils.jsArg(r.id)})">موافقة</button>` : ''}
          ${r.status !== 'completed' && r.status !== 'cancelled' ? `<button class="btn btn--link btn--sm" onclick="FacilitiesMaintenance.completeRequest(${Utils.jsArg(r.id)})">إكمال</button>` : ''}
        </td>
      </tr>
    `).join('');
  },

  renderMaintenanceSchedule() {
    const tbody = document.getElementById('schedule-table-body');
    if (!tbody) return;

    const search = document.getElementById('schedule-search')?.value.trim() || '';
    const statusFilter = document.getElementById('filter-schedule-status')?.value || '';
    const today = new Date().toISOString().split('T')[0];

    const schedule = this.maintenanceSchedule.filter(s => {
      const matchSearch = !search || this.getFacilityName(s.facilityId).includes(search) || (s.type || '').includes(search);
      let matchStatus = true;
      if (statusFilter === 'completed') matchStatus = s.status === 'completed';
      else if (statusFilter === 'today') matchStatus = s.date === today && s.status !== 'completed';
      else if (statusFilter === 'overdue') matchStatus = s.date < today && s.status !== 'completed';
      else if (statusFilter === 'upcoming') matchStatus = s.date > today && s.status !== 'completed';
      return matchSearch && matchStatus;
    });

    if (schedule.length === 0) {
      tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;">لا توجد صيانات مجدولة</td></tr>';
      return;
    }

    tbody.innerHTML = schedule.map(s => `
      <tr>
        <td>${Utils.escapeHtml(this.getFacilityName(s.facilityId))}</td>
        <td>${Utils.escapeHtml(s.type || '-')}</td>
        <td>${Utils.escapeHtml(s.technician || '-')}</td>
        <td>${Utils.escapeHtml(s.date || '-')}</td>
        <td>${Utils.escapeHtml(s.time || '-')}</td>
        <td><span class="status-badge status-badge--${s.status === 'completed' ? 'completed' : 'pending'}">${s.status === 'completed' ? 'مكتملة' : 'مجدولة'}</span></td>
        <td>
          <button class="btn btn--link btn--sm" onclick="FacilitiesMaintenance.deleteSchedule(${Utils.jsArg(s.id)})">حذف</button>
        </td>
      </tr>
    `).join('');
  },

  renderInventory() {
    const container = document.getElementById('inventory-list');
    if (!container) return;

    if (this.inventory.length === 0) {
      container.innerHTML = '<div class="empty-state"><div class="empty-state__title">لا توجد مواد في المخزون</div></div>';
      return;
    }

    container.innerHTML = this.inventory.map(i => {
      const level = i.quantity <= i.minStock ? 'low' : (i.quantity <= i.minStock * 2 ? 'medium' : 'high');
      return `
      <div class="inventory-item" style="display:flex;justify-content:space-between;align-items:center;padding:0.75rem 1rem;border-bottom:1px solid var(--color-border, #e5e7eb);">
        <div>
          <div style="font-weight:500;">${Utils.escapeHtml(i.name)}</div>
          <div style="font-size:0.875rem;color:var(--color-text-muted,#6b7280);">الحد الأدنى: ${i.minStock}</div>
        </div>
        <span class="stock-badge stock-badge--${level}">${i.quantity}</span>
      </div>`;
    }).join('');
  },

  getTypeLabel(type) {
    const labels = { classroom: 'فصل دراسي', lab: 'مختبر', office: 'مكتب', bathroom: 'دورة مياه', gym: 'صالة رياضية', cafeteria: 'مطعم', library: 'مكتبة' };
    return labels[type] || type;
  },

  getStatusLabel(status) {
    const labels = { excellent: 'ممتاز', good: 'جيد', fair: 'متوسط', poor: 'ضعيف', critical: 'حرج' };
    return labels[status] || status;
  },

  getPriorityLabel(priority) {
    const labels = { high: 'عالية', medium: 'متوسطة', low: 'منخفضة' };
    return labels[priority] || priority;
  },

  getRequestStatusLabel(status) {
    const labels = { pending: 'قيد الانتظار', 'in-progress': 'قيد التنفيذ', completed: 'مكتمل', cancelled: 'ملغي' };
    return labels[status] || status;
  },

  getFacilityName(id) {
    const facility = this.facilities.find(f => f.id === id);
    return facility ? facility.name : id;
  },

  viewFacility(id) {
    const f = this.facilities.find(x => x.id === id);
    if (!f) return;
    Toast.show(`${f.name} — ${this.getStatusLabel(f.status)}`, 'info');
  },

  editFacility(id) {
    Toast.show('تعديل المرفق قيد التطوير', 'info');
  },

  showCreateRequestModal() {
    Toast.show('إنشاء طلب صيانة قيد التطوير', 'info');
  },

  showScheduleModal() {
    Toast.show('جدولة صيانة قيد التطوير', 'info');
  },

  showAddInventoryModal() {
    Toast.show('إضافة مادة مخزون قيد التطوير', 'info');
  },

  approveRequest(id) {
    const r = this.maintenanceRequests.find(x => x.id === id);
    if (!r) return;
    r.status = 'in-progress';
    localStorage.setItem('maintenance_requests', JSON.stringify(this.maintenanceRequests));
    this.renderStats();
    this.renderMaintenanceRequests();
    Toast.show('تمت الموافقة على الطلب وبدء التنفيذ', 'success');
  },

  completeRequest(id) {
    const r = this.maintenanceRequests.find(x => x.id === id);
    if (!r) return;
    r.status = 'completed';
    localStorage.setItem('maintenance_requests', JSON.stringify(this.maintenanceRequests));
    const facility = this.facilities.find(f => f.id === r.facilityId);
    if (facility) facility.lastMaintenance = new Date().toISOString().split('T')[0];
    localStorage.setItem('facilities_list', JSON.stringify(this.facilities));
    this.renderStats();
    this.renderFacilities();
    this.renderMaintenanceRequests();
    Toast.show('تم إكمال طلب الصيانة', 'success');
  },

  deleteSchedule(id) {
    if (!confirm('هل أنت متأكد من حذف هذه الصيانة المجدولة؟')) return;
    this.maintenanceSchedule = this.maintenanceSchedule.filter(s => s.id !== id);
    localStorage.setItem('maintenance_schedule', JSON.stringify(this.maintenanceSchedule));
    this.renderMaintenanceSchedule();
    Toast.show('تم حذف الصيانة المجدولة', 'success');
  },

  exportReport() {
    const rows = [
      ['رقم الطلب', 'المرفق', 'المشكلة', 'الأولوية', 'الحالة', 'التاريخ'],
      ...this.maintenanceRequests.map(r => [r.id, this.getFacilityName(r.facilityId), r.problem, this.getPriorityLabel(r.priority), this.getRequestStatusLabel(r.status), r.date])
    ];
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'تقرير-الصيانة.csv';
    a.click();
    URL.revokeObjectURL(url);
    Toast.show('تم تصدير التقرير', 'success');
  },

  saveFacilities() {
    localStorage.setItem('facilities_list', JSON.stringify(this.facilities));
  },

  saveRequests() {
    localStorage.setItem('maintenance_requests', JSON.stringify(this.maintenanceRequests));
  },

  saveSchedule() {
    localStorage.setItem('maintenance_schedule', JSON.stringify(this.maintenanceSchedule));
  },

  saveInventory() {
    localStorage.setItem('maintenance_inventory', JSON.stringify(this.inventory));
  }
};
