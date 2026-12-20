// نظام الإعلانات والأخبار المحسّن
(function() {
  'use strict';

  const STORAGE_KEY = 'announcements_data';

  let announcements = [];

  // تهيئة النظام
  function init() {
    loadData();
    bindEvents();
    renderAnnouncements();
    renderByType();
    updateStats();
  }

  // تحميل البيانات
  function loadData() {
    const stored = localStorage.getItem(STORAGE_KEY);
    announcements = stored ? JSON.parse(stored) : [];

    // بيانات تجريبية
    if (announcements.length === 0) {
      announcements = [
        {
          id: 'ann_1',
          title: 'بداية الفصل الدراسي الجديد',
          type: 'academic',
          priority: 'important',
          audience: ['all'],
          content: 'يسرنا إعلان بداية الفصل الدراسي الجديد. نتمنى لجميع الطلاب عاماً دراسياً موفقاً.',
          date: '2026-11-01',
          time: '08:00',
          expiry: '2026-11-30',
          status: 'active',
          attachments: [],
          author: 'إدارة المدرسة',
          views: 125
        },
        {
          id: 'ann_2',
          title: 'يوم رياضي مدرسي',
          type: 'events',
          priority: 'normal',
          audience: ['students', 'teachers'],
          content: 'سيتم إقامة يوم رياضي مدرسي في 15 نوفمبر. المشاركة إلزامية لجميع الطلاب.',
          date: '2026-11-15',
          time: '09:00',
          expiry: '2026-11-15',
          status: 'scheduled',
          attachments: [],
          author: 'قسم الأنشطة',
          views: 0
        },
        {
          id: 'ann_3',
          title: 'اجتماع أولياء الأمور',
          type: 'admin',
          priority: 'urgent',
          audience: ['parents'],
          content: 'اجتماع هام لأولياء الأمور لمناقشة أداء الطلاب. الحضور إلزامي.',
          date: '2026-10-30',
          time: '16:00',
          expiry: '2026-10-30',
          status: 'active',
          attachments: [],
          author: 'إدارة المدرسة',
          views: 45
        }
      ];
      saveData();
    }
  }

  // حفظ البيانات
  function saveData() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(announcements));
  }

  // ربط الأحداث
  function bindEvents() {
    // نموذج إعلان جديد
    const form = document.getElementById('form-new-announcement');
    if (form) {
      form.addEventListener('submit', handleFormSubmit);
    }

    // زر جدولة
    const scheduleBtn = document.getElementById('btn-schedule');
    if (scheduleBtn) {
      scheduleBtn.addEventListener('click', handleSchedule);
    }

    // زر إعلان جديد
    const newAnnBtn = document.getElementById('btn-new-announcement');
    if (newAnnBtn) {
      newAnnBtn.addEventListener('click', () => {
        Modal.show(document.getElementById('modal-new-announcement'));
      });
    }

    // محرر النصوص الغني
    document.querySelectorAll('.rich-editor__toolbar button').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const command = btn.dataset.command;
        document.execCommand(command, false, null);
      });
    });

    // البحث والفلاتر
    const searchInput = document.getElementById('announcement-search');
    if (searchInput) {
      searchInput.addEventListener('input', handleSearch);
    }

    ['filter-audience', 'filter-priority', 'filter-status'].forEach(id => {
      const select = document.getElementById(id);
      if (select) {
        select.addEventListener('change', handleFilter);
      }
    });

    // تصدير
    const exportBtn = document.getElementById('btn-export');
    if (exportBtn) {
      exportBtn.addEventListener('click', handleExport);
    }
  }

  // معالجة إرسال النموذج
  function handleFormSubmit(e) {
    e.preventDefault();

    const title = document.getElementById('announcement-title').value;
    const type = document.getElementById('announcement-type').value;
    const priority = document.getElementById('announcement-priority').value;
    const content = document.getElementById('announcement-content').innerHTML;
    const date = document.getElementById('announcement-date').value;
    const time = document.getElementById('announcement-time').value;
    const expiry = document.getElementById('announcement-expiry').value;
    const sendNotification = document.getElementById('send-notification').checked;

    const audienceCheckboxes = document.querySelectorAll('#form-new-announcement input[type="checkbox"]:not(#send-notification)');
    const audience = Array.from(audienceCheckboxes)
      .filter(cb => cb.checked)
      .map(cb => cb.value);

    const auth = JSON.parse(localStorage.getItem('auth') || '{}');

    const announcement = {
      id: 'ann_' + Date.now(),
      title: title,
      type: type,
      priority: priority,
      audience: audience,
      content: content,
      date: date,
      time: time,
      expiry: expiry,
      status: 'active',
      attachments: [],
      author: auth.name || 'إدارة المدرسة',
      views: 0,
      createdAt: new Date().toISOString()
    };

    announcements.push(announcement);
    saveData();
    renderAnnouncements();
    renderByType();
    updateStats();

    // إعادة تعيين النموذج
    document.getElementById('form-new-announcement').reset();
    document.getElementById('announcement-content').innerHTML = '';

    Modal.hide(document.getElementById('modal-new-announcement'));

    if (sendNotification) {
      Toast.show('تم نشر الإعلان وإرسال الإشعارات', 'success');
    } else {
      Toast.show('تم نشر الإعلان بنجاح', 'success');
    }
  }

  // معالجة الجدولة
  function handleSchedule() {
    const announcement = {
      id: 'ann_' + Date.now(),
      title: document.getElementById('announcement-title').value,
      type: document.getElementById('announcement-type').value,
      priority: document.getElementById('announcement-priority').value,
      audience: Array.from(document.querySelectorAll('#form-new-announcement input[type="checkbox"]:not(#send-notification):checked')).map(cb => cb.value),
      content: document.getElementById('announcement-content').innerHTML,
      date: document.getElementById('announcement-date').value,
      time: document.getElementById('announcement-time').value,
      expiry: document.getElementById('announcement-expiry').value,
      status: 'scheduled',
      attachments: [],
      author: JSON.parse(localStorage.getItem('auth') || '{}').name || 'إدارة المدرسة',
      views: 0,
      createdAt: new Date().toISOString()
    };

    if (!announcement.title || !announcement.date) {
      Toast.show('يرجى ملء الحقول المطلوبة', 'error');
      return;
    }

    announcements.push(announcement);
    saveData();
    renderAnnouncements();
    renderByType();
    updateStats();

    document.getElementById('form-new-announcement').reset();
    document.getElementById('announcement-content').innerHTML = '';

    Modal.hide(document.getElementById('modal-new-announcement'));
    Toast.show('تم جدولة الإعلان بنجاح', 'success');
  }

  // عرض الإعلانات
  function renderAnnouncements() {
    const container = document.getElementById('announcements-list');
    if (!container) return;

    const filtered = getFilteredAnnouncements();

    if (filtered.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد إعلانات</div>
          <div class="empty-state__description">ابدأ بإضافة إعلانات جديدة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered.map(ann => `
      <div class="announcement-card ${Utils.escapeHtml(ann.priority)}">
        <div class="announcement-card__header">
          <div>
            <div class="announcement-card__title">${Utils.escapeHtml(ann.title)}</div>
            <div class="announcement-card__meta">
              <span>${Utils.escapeHtml(getTypeName(ann.type))}</span>
              <span>•</span>
              <span>${Utils.escapeHtml(ann.date)}</span>
              <span>•</span>
              <span>${Utils.escapeHtml(ann.author)}</span>
            </div>
          </div>
          <div>
            <span class="priority-badge ${Utils.escapeHtml(ann.priority)}">
              ${Utils.escapeHtml(getPriorityName(ann.priority))}
            </span>
          </div>
        </div>
        <div class="announcement-card__content">
          ${Utils.sanitizeHtml(ann.content)}
        </div>
        <div class="announcement-card__footer">
          <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
            ${ann.audience.map(a => `<span class="audience-tag">${Utils.escapeHtml(getAudienceName(a))}</span>`).join('')}
          </div>
          <div style="display: flex; gap: 0.5rem; align-items: center;">
            <span style="font-size: 0.875rem; color: var(--color-text-secondary);">
              ${ann.views} مشاهدة
            </span>
            <button class="btn btn--icon btn--sm" onclick="window.AnnouncementsEnhanced.viewAnnouncement(${Utils.jsArg(ann.id)})" title="عرض">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="window.AnnouncementsEnhanced.editAnnouncement(${Utils.jsArg(ann.id)})" title="تعديل">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="window.AnnouncementsEnhanced.deleteAnnouncement(${Utils.jsArg(ann.id)})" title="حذف">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </div>
      </div>
    `).join('');
  }

  // عرض حسب النوع
  function renderByType() {
    const types = ['academic', 'events', 'admin', 'scheduled'];
    
    types.forEach(type => {
      const container = document.getElementById(`${type}-announcements`);
      if (!container) return;

      let filtered;
      if (type === 'scheduled') {
        filtered = announcements.filter(a => a.status === 'scheduled');
      } else {
        filtered = announcements.filter(a => a.type === type && a.status === 'active');
      }

      if (filtered.length === 0) {
        container.innerHTML = `
          <div class="empty-state">
            <div class="empty-state__title">لا توجد إعلانات</div>
          </div>
        `;
        return;
      }

      container.innerHTML = filtered.map(ann => `
        <div class="announcement-card ${Utils.escapeHtml(ann.priority)}">
          <div class="announcement-card__header">
            <div>
              <div class="announcement-card__title">${Utils.escapeHtml(ann.title)}</div>
              <div class="announcement-card__meta">
                <span>${Utils.escapeHtml(ann.date)}</span>
                <span>•</span>
                <span>${Utils.escapeHtml(ann.author)}</span>
              </div>
            </div>
            <span class="priority-badge ${Utils.escapeHtml(ann.priority)}">
              ${Utils.escapeHtml(getPriorityName(ann.priority))}
            </span>
          </div>
          <div class="announcement-card__content">
            ${Utils.sanitizeHtml(ann.content)}
          </div>
        </div>
      `).join('');
    });
  }

  // الحصول على الإعلانات المفلترة
  function getFilteredAnnouncements() {
    const search = document.getElementById('announcement-search')?.value.toLowerCase() || '';
    const audience = document.getElementById('filter-audience')?.value || '';
    const priority = document.getElementById('filter-priority')?.value || '';
    const status = document.getElementById('filter-status')?.value || '';

    return announcements.filter(ann => {
      const matchSearch = ann.title.toLowerCase().includes(search) ||
                         ann.content.toLowerCase().includes(search);
      const matchAudience = !audience || ann.audience.includes(audience) || ann.audience.includes('all');
      const matchPriority = !priority || ann.priority === priority;
      const matchStatus = !status || ann.status === status;

      return matchSearch && matchAudience && matchPriority && matchStatus;
    });
  }

  // معالجة البحث
  function handleSearch() {
    renderAnnouncements();
  }

  // معالجة الفلترة
  function handleFilter() {
    renderAnnouncements();
  }

  // تحديث الإحصائيات
  function updateStats() {
    const total = announcements.length;
    const active = announcements.filter(a => a.status === 'active').length;
    const urgent = announcements.filter(a => a.priority === 'urgent').length;
    const thisMonth = announcements.filter(a => {
      const date = new Date(a.date);
      const now = new Date();
      return date.getMonth() === now.getMonth() && date.getFullYear() === now.getFullYear();
    }).length;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-active').textContent = active;
    document.getElementById('stat-urgent').textContent = urgent;
    document.getElementById('stat-month').textContent = thisMonth;
  }

  // الحصول على اسم النوع
  function getTypeName(type) {
    const names = {
      general: 'عام',
      academic: 'أكاديمي',
      events: 'الفعاليات',
      admin: 'إداري',
      emergency: 'طوارئ'
    };
    return names[type] || type;
  }

  // الحصول على اسم الأولوية
  function getPriorityName(priority) {
    const names = {
      normal: 'عادي',
      important: 'مهم',
      urgent: 'عاجل'
    };
    return names[priority] || priority;
  }

  // الحصول على اسم الفئة
  function getAudienceName(audience) {
    const names = {
      all: 'الجميع',
      students: 'الطلاب',
      teachers: 'المعلمون',
      parents: 'أولياء الأمور',
      staff: 'الموظفون'
    };
    return names[audience] || audience;
  }

  // عرض الإعلان
  function viewAnnouncement(id) {
    const ann = announcements.find(a => a.id === id);
    if (!ann) return;

    // زيادة المشاهدات
    ann.views++;
    saveData();
    updateStats();

    const details = `
      <div style="padding: 1rem;">
        <h3>${Utils.escapeHtml(ann.title)}</h3>
        <div style="margin: 1rem 0; color: var(--color-text-secondary);">
          <span>${Utils.escapeHtml(getTypeName(ann.type))}</span> •
          <span>${Utils.escapeHtml(ann.date)} ${Utils.escapeHtml(ann.time)}</span> •
          <span>${Utils.escapeHtml(ann.author)}</span>
        </div>
        <span class="priority-badge ${Utils.escapeHtml(ann.priority)}">
          ${Utils.escapeHtml(getPriorityName(ann.priority))}
        </span>
        <hr style="margin: 1rem 0;">
        <div style="line-height: 1.6;">${Utils.sanitizeHtml(ann.content)}</div>
        <hr style="margin: 1rem 0;">
        <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
          ${ann.audience.map(a => `<span class="audience-tag">${Utils.escapeHtml(getAudienceName(a))}</span>`).join('')}
        </div>
        <div style="margin-top: 1rem; font-size: 0.875rem; color: var(--color-text-secondary);">
          المشاهدات: ${ann.views}
        </div>
      </div>
    `;

    Modal.show(details);
  }

  // تعديل الإعلان
  function editAnnouncement(id) {
    Toast.show('ميزة التعديل قريباً', 'info');
  }

  // حذف الإعلان
  function deleteAnnouncement(id) {
    if (!confirm('هل أنت متأكد من حذف هذا الإعلان؟')) return;

    announcements = announcements.filter(a => a.id !== id);
    saveData();
    renderAnnouncements();
    renderByType();
    updateStats();

    Toast.show('تم حذف الإعلان بنجاح', 'success');
  }

  // معالجة التصدير
  function handleExport() {
    const headers = ['العنوان', 'النوع', 'الأولوية', 'التاريخ', 'الحالة', 'المؤلف', 'المشاهدات'];
    const rows = announcements.map(a => [
      a.title,
      getTypeName(a.type),
      getPriorityName(a.priority),
      a.date,
      a.status,
      a.author,
      a.views
    ].map(c => Utils.csvCell(c)));

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'announcements_report.csv';
    link.click();

    Toast.show('تم تصدير التقرير بنجاح', 'success');
  }

  // تصدير الوظائف العامة
  window.AnnouncementsEnhanced = {
    viewAnnouncement,
    editAnnouncement,
    deleteAnnouncement
  };

  // بدء التهيئة
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
