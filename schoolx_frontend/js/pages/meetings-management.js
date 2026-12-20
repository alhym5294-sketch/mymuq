// نظام إدارة الاجتماعات
(function() {
  'use strict';

  const STORAGE_KEY = 'meetings_data';
  const MINUTES_KEY = 'meeting_minutes';

  let meetings = [];
  let minutes = [];
  let currentAgenda = [];

  // تهيئة النظام
  function init() {
    loadData();
    bindEvents();
    renderMeetings();
    renderUpcoming();
    renderMinutes();
    updateStats();
  }

  // تحميل البيانات
  function loadData() {
    const storedMeetings = localStorage.getItem(STORAGE_KEY);
    const storedMinutes = localStorage.getItem(MINUTES_KEY);

    meetings = storedMeetings ? JSON.parse(storedMeetings) : [];
    minutes = storedMinutes ? JSON.parse(storedMinutes) : [];

    // بيانات تجريبية
    if (meetings.length === 0) {
      meetings = [
        {
          id: 'meet_1',
          title: 'اجتماع مجلس الإدارة الشهري',
          type: 'board',
          date: '2026-11-01',
          time: '09:00',
          duration: 90,
          location: 'قاعة الاجتماعات',
          status: 'scheduled',
          participants: ['p1', 'p2', 'p3'],
          agenda: [
            'مراجعة الميزانية',
            'تقرير الأداء',
            'خطط التطوير'
          ],
          notes: 'اجتماع هام لمناقشة الشؤون المالية'
        },
        {
          id: 'meet_2',
          title: 'اجتماع المعلمين الأسبوعي',
          type: 'teachers',
          date: '2026-10-30',
          time: '14:00',
          duration: 60,
          location: 'قاعة المعلمين',
          status: 'scheduled',
          participants: ['p1', 'p2', 'p3', 'p4'],
          agenda: [
            'مناقشة المناهج',
            'تقييم الطلاب',
            'الفعاليات القادمة'
          ],
          notes: ''
        },
        {
          id: 'meet_3',
          title: 'اجتماع أولياء الأمور',
          type: 'parents',
          date: '2026-10-25',
          time: '16:00',
          duration: 120,
          location: 'قاعة المحاضرات',
          status: 'completed',
          participants: ['p1', 'p2', 'p4'],
          agenda: [
            'أداء الطلاب',
            'الأنشطة المدرسية',
            'المرافق المدرسية'
          ],
          notes: 'تم الانعقاد بنجاح'
        }
      ];
      saveData();
    }

    if (minutes.length === 0) {
      minutes = [
        {
          meetingId: 'meet_3',
          meetingTitle: 'اجتماع أولياء الأمور',
          date: '2026-10-25',
          discussion: [
            'ناقش أولياء الأمور أداء أبنائهم',
            'تم تقديم شروحات حول الأنشطة المدرسية',
            'الآباء أبدوا رضاهم عن المرافق'
          ],
          decisions: [
            'زيادة عدد الأنشطة الرياضية',
            'تحديث المرافق الرياضية',
            'إضافة دورات تدريبية للمعلمين'
          ],
          tasks: [
            { task: 'إعداد خطة الأنشطة', assignee: 'p4', deadline: '2026-11-05', status: 'pending' },
            { task: 'تقدير تكلفة التحديثات', assignee: 'p5', deadline: '2026-11-10', status: 'pending' }
          ]
        }
      ];
      localStorage.setItem(MINUTES_KEY, JSON.stringify(minutes));
    }
  }

  // حفظ البيانات
  function saveData() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(meetings));
  }

  // ربط الأحداث
  function bindEvents() {
    // نموذج اجتماع جديد
    const form = document.getElementById('form-new-meeting');
    if (form) {
      form.addEventListener('submit', handleFormSubmit);
    }

    // إضافة بند للأجندة
    const addAgendaBtn = document.getElementById('btn-add-agenda');
    if (addAgendaBtn) {
      addAgendaBtn.addEventListener('click', handleAddAgenda);
    }

    // البحث والفلاتر
    const searchInput = document.getElementById('meeting-search');
    if (searchInput) {
      searchInput.addEventListener('input', handleSearch);
    }

    ['filter-type', 'filter-status'].forEach(id => {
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

    // زر اجتماع جديد
    const newMeetingBtn = document.getElementById('btn-new-meeting');
    if (newMeetingBtn) {
      newMeetingBtn.addEventListener('click', () => {
        Modal.show(document.getElementById('modal-new-meeting'));
      });
    }
  }

  // معالجة إضافة بند للأجندة
  function handleAddAgenda() {
    const input = document.getElementById('agenda-input');
    const value = input.value.trim();

    if (!value) return;

    currentAgenda.push(value);
    renderAgenda();
    input.value = '';
  }

  // عرض الأجندة
  function renderAgenda() {
    const container = document.getElementById('agenda-list');
    if (!container) return;

    container.innerHTML = currentAgenda.map((item, index) => `
      <div class="agenda-item">
        <span>${index + 1}. ${Utils.escapeHtml(item)}</span>
        <button type="button" class="btn btn--icon btn--sm" onclick="window.MeetingsManagement.removeAgenda(${index})">
          <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
    `).join('');
  }

  // إزالة بند من الأجندة
  function removeAgenda(index) {
    currentAgenda.splice(index, 1);
    renderAgenda();
  }

  // معالجة إرسال النموذج
  function handleFormSubmit(e) {
    e.preventDefault();

    const title = document.getElementById('meeting-title').value;
    const type = document.getElementById('meeting-type').value;
    const date = document.getElementById('meeting-date').value;
    const time = document.getElementById('meeting-time').value;
    const duration = parseInt(document.getElementById('meeting-duration').value);
    const location = document.getElementById('meeting-location').value;
    const notes = document.getElementById('meeting-notes').value;

    const participantsSelect = document.getElementById('meeting-participants');
    const participants = Array.from(participantsSelect.selectedOptions).map(opt => opt.value);

    const meeting = {
      id: 'meet_' + Date.now(),
      title: title,
      type: type,
      date: date,
      time: time,
      duration: duration,
      location: location,
      status: 'scheduled',
      participants: participants,
      agenda: [...currentAgenda],
      notes: notes
    };

    meetings.push(meeting);
    saveData();
    renderMeetings();
    renderUpcoming();
    updateStats();

    // إعادة تعيين النموذج
    document.getElementById('form-new-meeting').reset();
    currentAgenda = [];
    renderAgenda();

    Modal.hide(document.getElementById('modal-new-meeting'));
    Toast.show('تم إنشاء الاجتماع بنجاح', 'success');
  }

  // عرض الاجتماعات
  function renderMeetings() {
    const tbody = document.getElementById('meetings-tbody');
    const emptyState = document.getElementById('meetings-empty');

    if (!tbody) return;

    const filtered = getFilteredMeetings();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = filtered.map(meeting => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(meeting.title)}</div>
          <div style="font-size: 0.875rem; color: var(--color-text-secondary);">
            ${meeting.duration} دقيقة
          </div>
        </td>
        <td>${Utils.escapeHtml(getTypeName(meeting.type))}</td>
        <td>${Utils.escapeHtml(meeting.date)}</td>
        <td>${Utils.escapeHtml(meeting.time)}</td>
        <td>${Utils.escapeHtml(meeting.location)}</td>
        <td>
          <span class="meeting-status ${Utils.escapeHtml(meeting.status)}">
            ${Utils.escapeHtml(getStatusName(meeting.status))}
          </span>
        </td>
        <td>
          <button class="btn btn--icon btn--sm" onclick="window.MeetingsManagement.viewMeeting(${Utils.jsArg(meeting.id)})" title="عرض">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
          </button>
          <button class="btn btn--icon btn--sm" onclick="window.MeetingsManagement.startMeeting(${Utils.jsArg(meeting.id)})" title="بدء الاجتماع">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          </button>
          <button class="btn btn--icon btn--sm" onclick="window.MeetingsManagement.deleteMeeting(${Utils.jsArg(meeting.id)})" title="حذف">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          </button>
        </td>
      </tr>
    `).join('');
  }

  // عرض الاجتماعات القادمة
  function renderUpcoming() {
    const container = document.getElementById('upcoming-timeline');
    if (!container) return;

    const upcoming = meetings
      .filter(m => m.status === 'scheduled')
      .sort((a, b) => new Date(a.date) - new Date(b.date))
      .slice(0, 5);

    if (upcoming.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد اجتماعات قادمة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = upcoming.map(meeting => `
      <div class="timeline-item">
        <div style="font-weight: 600; margin-bottom: 0.25rem;">${Utils.escapeHtml(meeting.title)}</div>
        <div style="color: var(--color-text-secondary); font-size: 0.875rem;">
          ${Utils.escapeHtml(meeting.date)} - ${Utils.escapeHtml(meeting.time)}
        </div>
        <div style="color: var(--color-text-secondary); font-size: 0.875rem;">
          ${Utils.escapeHtml(meeting.location)}
        </div>
        <div style="margin-top: 0.5rem;">
          <span class="meeting-status ${Utils.escapeHtml(meeting.status)}">
            ${Utils.escapeHtml(getStatusName(meeting.status))}
          </span>
        </div>
      </div>
    `).join('');
  }

  // عرض المحاضر
  function renderMinutes() {
    const container = document.getElementById('minutes-list');
    if (!container) return;

    if (minutes.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد محاضر</div>
        </div>
      `;
      return;
    }

    container.innerHTML = minutes.map(minute => `
      <div class="card" style="margin-bottom: 1rem;">
        <div class="card__header">
          <h3 class="card__title">${Utils.escapeHtml(minute.meetingTitle)}</h3>
          <div style="font-size: 0.875rem; color: var(--color-text-secondary);">
            ${Utils.escapeHtml(minute.date)}
          </div>
        </div>
        <div class="card__body">
          <h4>النقاط المداولة:</h4>
          <ul>
            ${minute.discussion.map(d => `<li>${Utils.escapeHtml(d)}</li>`).join('')}
          </ul>
          <h4>القرارات المتخذة:</h4>
          <ul>
            ${minute.decisions.map(d => `<li>${Utils.escapeHtml(d)}</li>`).join('')}
          </ul>
          <h4>المهام الموكلة:</h4>
          <ul>
            ${minute.tasks.map(t => `
              <li>
                ${Utils.escapeHtml(t.task)} - ${Utils.escapeHtml(t.assignee)} (${Utils.escapeHtml(t.deadline)})
                <span class="badge badge--${t.status === 'completed' ? 'success' : 'warning'}">
                  ${t.status === 'completed' ? 'مكتمل' : 'قيد التنفيذ'}
                </span>
              </li>
            `).join('')}
          </ul>
        </div>
      </div>
    `).join('');
  }

  // الحصول على الاجتماعات المفلترة
  function getFilteredMeetings() {
    const search = document.getElementById('meeting-search')?.value.toLowerCase() || '';
    const type = document.getElementById('filter-type')?.value || '';
    const status = document.getElementById('filter-status')?.value || '';

    return meetings.filter(meeting => {
      const matchSearch = meeting.title.toLowerCase().includes(search) ||
                         meeting.location.toLowerCase().includes(search);
      const matchType = !type || meeting.type === type;
      const matchStatus = !status || meeting.status === status;

      return matchSearch && matchType && matchStatus;
    });
  }

  // معالجة البحث
  function handleSearch() {
    renderMeetings();
  }

  // معالجة الفلترة
  function handleFilter() {
    renderMeetings();
  }

  // تحديث الإحصائيات
  function updateStats() {
    const total = meetings.length;
    const upcoming = meetings.filter(m => m.status === 'scheduled').length;
    const inProgress = meetings.filter(m => m.status === 'in-progress').length;
    const completed = meetings.filter(m => m.status === 'completed').length;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-upcoming').textContent = upcoming;
    document.getElementById('stat-in-progress').textContent = inProgress;
    document.getElementById('stat-completed').textContent = completed;
  }

  // الحصول على اسم النوع
  function getTypeName(type) {
    const names = {
      board: 'مجلس الإدارة',
      teachers: 'اجتماع المعلمين',
      parents: 'اجتماع أولياء الأمور',
      department: 'اجتماع الإدارات',
      committee: 'اجتماع اللجان'
    };
    return names[type] || type;
  }

  // الحصول على اسم الحالة
  function getStatusName(status) {
    const names = {
      scheduled: 'مجدول',
      'in-progress': 'قيد الانعقاد',
      completed: 'مكتمل',
      cancelled: 'ملغي',
      postponed: 'مؤجل'
    };
    return names[status] || status;
  }

  // عرض الاجتماع
  function viewMeeting(id) {
    const meeting = meetings.find(m => m.id === id);
    if (!meeting) return;

    const details = `
      <div style="padding: 1rem;">
        <h3>${Utils.escapeHtml(meeting.title)}</h3>
        <p><strong>النوع:</strong> ${Utils.escapeHtml(getTypeName(meeting.type))}</p>
        <p><strong>التاريخ:</strong> ${Utils.escapeHtml(meeting.date)}</p>
        <p><strong>الوقت:</strong> ${Utils.escapeHtml(meeting.time)}</p>
        <p><strong>الموقع:</strong> ${Utils.escapeHtml(meeting.location)}</p>
        <p><strong>المدة:</strong> ${meeting.duration} دقيقة</p>
        <p><strong>الحالة:</strong> ${Utils.escapeHtml(getStatusName(meeting.status))}</p>
        <hr style="margin: 1rem 0;">
        <h4>المشاركون:</h4>
        <p>${meeting.participants.length} مشارك</p>
        <hr style="margin: 1rem 0;">
        <h4>الأجندة:</h4>
        <ul>
          ${meeting.agenda.map(a => `<li>${Utils.escapeHtml(a)}</li>`).join('')}
        </ul>
        <hr style="margin: 1rem 0;">
        <p><strong>ملاحظات:</strong> ${Utils.escapeHtml(meeting.notes || '-')}</p>
      </div>
    `;

    Modal.show(details);
  }

  // بدء الاجتماع
  function startMeeting(id) {
    const meeting = meetings.find(m => m.id === id);
    if (!meeting) return;

    meeting.status = 'in-progress';
    saveData();
    renderMeetings();
    renderUpcoming();
    updateStats();

    Toast.show('تم بدء الاجتماع', 'success');
  }

  // حذف الاجتماع
  function deleteMeeting(id) {
    if (!confirm('هل أنت متأكد من حذف هذا الاجتماع؟')) return;

    meetings = meetings.filter(m => m.id !== id);
    saveData();
    renderMeetings();
    renderUpcoming();
    updateStats();

    Toast.show('تم حذف الاجتماع بنجاح', 'success');
  }

  // معالجة التصدير
  function handleExport() {
    const headers = ['العنوان', 'النوع', 'التاريخ', 'الوقت', 'الموقع', 'الحالة', 'المشاركون'];
    const rows = meetings.map(m => [
      m.title,
      getTypeName(m.type),
      m.date,
      m.time,
      m.location,
      getStatusName(m.status),
      m.participants.length
    ].map(c => Utils.csvCell(c)));

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'meetings_report.csv';
    link.click();

    Toast.show('تم تصدير التقرير بنجاح', 'success');
  }

  // تصدير الوظائف العامة
  window.MeetingsManagement = {
    removeAgenda,
    viewMeeting,
    startMeeting,
    deleteMeeting
  };

  // بدء التهيئة
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
