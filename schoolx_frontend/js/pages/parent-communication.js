/* منطق صفحة تواصل أولياء الأمور */
const ParentCommunication = {
  currentTab: 'parents',

  init() {
    this.bindEvents();
    this.renderStats();
    this.renderParents();
    this.initTabs();
  },

  bindEvents() {
    // زر إضافة ولي أمر
    document.getElementById('btn-add-parent')?.addEventListener('click', () => {
      this.showAddParentModal();
    });

    // البحث
    document.getElementById('parent-search')?.addEventListener('input', (e) => {
      this.renderParents(e.target.value);
    });

    // المرشحات
    document.getElementById('filter-status')?.addEventListener('change', () => {
      this.renderParents();
    });

    document.getElementById('filter-grade')?.addEventListener('change', () => {
      this.renderParents();
    });

    // إرسال رسالة
    document.getElementById('btn-send-message')?.addEventListener('click', () => {
      this.sendMessage();
    });

    document.getElementById('chat-input')?.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') this.sendMessage();
    });

    // جدولة اجتماع
    document.getElementById('btn-schedule-meeting')?.addEventListener('click', () => {
      this.showScheduleMeetingModal();
    });

    // إضافة ملاحظة
    document.getElementById('btn-add-feedback')?.addEventListener('click', () => {
      this.showAddFeedbackModal();
    });

    // التصدير
    document.getElementById('btn-export')?.addEventListener('click', () => {
      this.exportData();
    });
  },

  initTabs() {
    const tabs = document.querySelectorAll('[data-tab]');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        const tabId = tab.getAttribute('data-tab');
        this.switchTab(tabId);
      });
    });
  },

  switchTab(tabId) {
    // تحديث أزرار التبويبات
    document.querySelectorAll('[data-tab]').forEach(tab => {
      tab.classList.toggle('tab--active', tab.getAttribute('data-tab') === tabId);
    });

    // تحديث محتوى التبويب
    document.querySelectorAll('.tab-content').forEach(content => {
      content.classList.toggle('tab-content--active', content.id === `tab-${tabId}`);
    });

    this.currentTab = tabId;
  },

  renderStats() {
    const stats = ParentsData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-active').textContent = stats.active;
    document.getElementById('stat-new').textContent = stats.newThisMonth;
  },

  renderParents(searchQuery = '') {
    const tbody = document.getElementById('parents-tbody');
    const emptyState = document.getElementById('parents-empty');
    const search = document.getElementById('parent-search')?.value || searchQuery;
    const statusFilter = document.getElementById('filter-status')?.value || '';

    let parents = ParentsData.getParents();

    // تطبيق البحث
    if (search) {
      parents = ParentsData.searchParents(search);
    }

    // تطبيق المرشحات
    if (statusFilter) {
      parents = parents.filter(p => p.status === statusFilter);
    }

    if (parents.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = parents.map(parent => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(parent.name)}</div>
          <div style="font-size: 0.875rem; color: var(--color-text-muted);">${Utils.escapeHtml(parent.id)}</div>
        </td>
        <td>${Utils.escapeHtml(parent.email)}</td>
        <td>${Utils.escapeHtml(parent.phone)}</td>
        <td>
          <span class="badge badge--info">${parent.students.length} طلاب</span>
        </td>
        <td>
          <span class="badge badge--${parent.status === 'active' ? 'success' : 'warning'}">
            ${parent.status === 'active' ? I18n.t('parentCommunication.active') : I18n.t('parentCommunication.inactive')}
          </span>
        </td>
        <td>${Utils.escapeHtml(parent.joined)}</td>
        <td>
          <div style="display: flex; gap: 0.5rem;">
            <button class="btn btn--link btn--sm" onclick="ParentCommunication.viewParent(${Utils.jsArg(parent.id)})" data-i18n="common.view">عرض</button>
            <button class="btn btn--link btn--sm" onclick="ParentCommunication.editParent(${Utils.jsArg(parent.id)})" data-i18n="common.edit">تعديل</button>
            <button class="btn btn--link btn--sm btn--danger" onclick="ParentCommunication.deleteParent(${Utils.jsArg(parent.id)})" data-i18n="common.delete">حذف</button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  showAddParentModal() {
    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="parentCommunication.addParent">إضافة حساب ولي الأمر</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="parent-form">
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.parentName">اسم ولي الأمر</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.email">البريد الإلكتروني</label>
            <input type="email" name="email" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.phone">الهاتف</label>
            <input type="tel" name="phone" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.students">الطلاب (أرقام الطلاب مفصولة بفواصل)</label>
            <input type="text" name="students" class="form-input" placeholder="ST-2024-001, ST-2024-002" />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">إلغاء</button>
        <button class="btn btn--primary" id="btn-save-parent" data-i18n="common.save">حفظ</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-save-parent')?.addEventListener('click', () => {
      const form = document.getElementById('parent-form');
      const formData = new FormData(form);
      const students = formData.get('students')?.split(',').map(s => s.trim()).filter(s => s) || [];

      const parent = {
        name: formData.get('name'),
        email: formData.get('email'),
        phone: formData.get('phone'),
        students: students
      };

      ParentsData.addParent(parent);
      Modal.close();
      this.renderStats();
      this.renderParents();
      Toast.show('تم الحفظ بنجاح', 'success');
    });
  },

  viewParent(id) {
    const parent = ParentsData.getParentById(id);
    if (!parent) return;

    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(parent.name)}</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
          <div>
            <label class="form-label" data-i18n="parentCommunication.email">البريد الإلكتروني</label>
            <div>${Utils.escapeHtml(parent.email)}</div>
          </div>
          <div>
            <label class="form-label" data-i18n="parentCommunication.phone">الهاتف</label>
            <div>${Utils.escapeHtml(parent.phone)}</div>
          </div>
          <div>
            <label class="form-label" data-i18n="parentCommunication.students">الطلاب</label>
            <div>${Utils.escapeHtml(parent.students.join(', '))}</div>
          </div>
          <div>
            <label class="form-label" data-i18n="parentCommunication.status">الحالة</label>
            <div>${Utils.escapeHtml(this.getStatusLabel(parent.status))}</div>
          </div>
          <div>
            <label class="form-label" data-i18n="parentCommunication.joined">تاريخ الانضمام</label>
            <div>${Utils.escapeHtml(parent.joined)}</div>
          </div>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.close">إغلاق</button>
      </div>
    `;

    Modal.show(modalHTML);
  },

  editParent(id) {
    const parent = ParentsData.getParentById(id);
    if (!parent) return;

    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="parentCommunication.editParent">تعديل ولي الأمر</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="parent-form">
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.parentName">اسم ولي الأمر</label>
            <input type="text" name="name" class="form-input" value="${Utils.escapeHtml(parent.name)}" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.email">البريد الإلكتروني</label>
            <input type="email" name="email" class="form-input" value="${Utils.escapeHtml(parent.email)}" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.phone">الهاتف</label>
            <input type="tel" name="phone" class="form-input" value="${Utils.escapeHtml(parent.phone)}" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.status">الحالة</label>
            <select name="status" class="form-select">
              <option value="active" ${parent.status === 'active' ? 'selected' : ''}>نشط</option>
              <option value="inactive" ${parent.status === 'inactive' ? 'selected' : ''}>غير نشط</option>
            </select>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">إلغاء</button>
        <button class="btn btn--primary" id="btn-update-parent" data-i18n="common.save">حفظ</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-update-parent')?.addEventListener('click', () => {
      const form = document.getElementById('parent-form');
      const formData = new FormData(form);

      const updates = {
        name: formData.get('name'),
        email: formData.get('email'),
        phone: formData.get('phone'),
        status: formData.get('status')
      };

      ParentsData.updateParent(id, updates);
      Modal.close();
      this.renderStats();
      this.renderParents();
      Toast.show('تم الحفظ بنجاح', 'success');
    });
  },

  deleteParent(id) {
    if (!confirm(I18n.t('common.confirm'))) return;

    ParentsData.deleteParent(id);
    this.renderStats();
    this.renderParents();
    Toast.show('تم الحذف بنجاح', 'success');
  },

  sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input?.value.trim();

    if (!message) return;

    const chatMessages = document.getElementById('chat-messages');
    const now = new Date();
    const time = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });

    const messageHTML = `
      <div class="chat-message chat-message--sent">
        <div class="chat-message__content">
          <div class="chat-message__text">${Utils.escapeHtml(message)}</div>
          <div class="chat-message__time">${time}</div>
        </div>
      </div>
    `;

    chatMessages.insertAdjacentHTML('beforeend', messageHTML);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    input.value = '';

    Toast.show('تم إرسال الرسالة بنجاح', 'success');
  },

  showScheduleMeetingModal() {
    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="parentCommunication.scheduleMeeting">جدولة اجتماع</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="meeting-form">
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.meetingTitle">عنوان الاجتماع</label>
            <input type="text" name="title" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.meetingDate">التاريخ</label>
            <input type="date" name="date" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.meetingTime">الوقت</label>
            <input type="time" name="time" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.meetingDuration">المدة (بالدقائق)</label>
            <input type="number" name="duration" class="form-input" value="30" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.meetingNotes">الملاحظات</label>
            <textarea name="notes" class="form-input" rows="3"></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">إلغاء</button>
        <button class="btn btn--primary" id="btn-schedule" data-i18n="parentCommunication.schedule">جدولة</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-schedule')?.addEventListener('click', () => {
      Modal.close();
      Toast.show(I18n.t('parentCommunication.meetingScheduled'), 'success');
    });
  },

  showAddFeedbackModal() {
    const modalHTML = `
      <div class="modal__header">
        <h3 class="modal__title" data-i18n="parentCommunication.addFeedback">إضافة ملاحظة</h3>
        <button class="modal__close" data-modal-close>&times;</button>
      </div>
      <div class="modal__body">
        <form id="feedback-form">
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.feedbackTitle">عنوان الملاحظة</label>
            <input type="text" name="title" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.feedbackType">النوع</label>
            <select name="type" class="form-select">
              <option value="performance" data-i18n="parentCommunication.performance">الأداء</option>
              <option value="behavior" data-i18n="parentCommunication.behavior">السلوك</option>
              <option value="attendance" data-i18n="parentCommunication.attendance">الحضور</option>
              <option value="general" data-i18n="parentCommunication.general">عام</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.parentName">ولي الأمر</label>
            <select name="parent" class="form-select">
              ${ParentsData.getParents().map(p => `<option value="${Utils.escapeHtml(p.id)}">${Utils.escapeHtml(p.name)}</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="parentCommunication.feedbackContent">المحتوى</label>
            <textarea name="content" class="form-input" rows="4" required></textarea>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close data-i18n="common.cancel">إلغاء</button>
        <button class="btn btn--primary" id="btn-add-feedback-submit" data-i18n="parentCommunication.addFeedback">إضافة ملاحظة</button>
      </div>
    `;

    Modal.show(modalHTML);

    document.getElementById('btn-add-feedback-submit')?.addEventListener('click', () => {
      Modal.close();
      Toast.show(I18n.t('parentCommunication.feedbackAdded'), 'success');
    });
  },

  getStatusLabel(status) {
    const labels = {
      active: 'نشط',
      inactive: 'غير نشط'
    };
    return labels[status] || status;
  },

  exportData() {
    const parents = ParentsData.getParents();
    const csv = [
      ['المعرف', 'الاسم', 'البريد الإلكتروني', 'الهاتف', 'الطلاب', 'الحالة', 'تاريخ الانضمام'].join(','),
      ...parents.map(p => [p.id, p.name, p.email, p.phone, p.students.join(';'), this.getStatusLabel(p.status), p.joined].map(c => Utils.csvCell(c)).join(','))
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'تصدير-أولياء-الأمور.csv';
    a.click();
    URL.revokeObjectURL(url);

    Toast.show('تم التصدير بنجاح', 'success');
  }
};

// التهيئة عند جاهزية هيكل الصفحة
document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('communication-tabs')) {
    await I18n.init();
    ParentCommunication.init();
    I18n.apply();
  }
});
