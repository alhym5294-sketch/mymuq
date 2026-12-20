/* صفحة الأنشطة — الرياضة والفنون والأنشطة اللاصفية */
const ActivitiesPage = {
  _filtered: [],
  _page: 1,
  _perPage: 10,

  init() {
    ActivitiesData.init();
    this._filtered = [...ActivitiesData.list];
    this.renderStats();
    this.renderTable();
    this.bindFilters();
  },

  refresh() {
    ActivitiesData.init();
    this._page = 1;
    const search = document.getElementById('activity-search');
    const type = document.getElementById('filter-type');
    const status = document.getElementById('filter-status');
    const q = (search?.value || '').toLowerCase().trim();
    this._filtered = ActivitiesData.list.filter(item => {
      const matchQ = !q || [item.name, item.nameAr, item.instructor, item.description].some(v => (v || '').toLowerCase().includes(q));
      const matchType = !type?.value || item.type === type.value;
      const matchStatus = !status?.value || item.status === status.value;
      return matchQ && matchType && matchStatus;
    });
    this.renderStats();
    this.renderTable();
  },

  renderStats() {
    const stats = ActivitiesData.getStats();
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-activities', stats.total);
    set('stat-sports', stats.sports);
    set('stat-arts', stats.arts);
    set('stat-participants', stats.participants);
  },

  bindFilters() {
    const search = document.getElementById('activity-search');
    const type = document.getElementById('filter-type');
    const status = document.getElementById('filter-status');

    const apply = Utils.debounce(() => this.refresh(), 200);
    [search, type, status].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-add-activity')?.addEventListener('click', () => {
      this.openActivityModal();
    });

    document.getElementById('btn-export-activities')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  openActivityModal(activity = null) {
    const isEdit = !!activity;
    Modal.open({
      title: isEdit ? I18n.t('activities.editActivity') : I18n.t('activities.addActivity'),
      content: `
        <form id="activity-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="activity-name" data-i18n="activities.activityName">${I18n.t('activities.activityName')}</label>
            <input type="text" id="activity-name" name="name" class="form-input" value="${Utils.escapeHtml(activity?.name || '')}" required />
            <div class="form-error" id="activity-name-error" hidden></div>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="activity-type" data-i18n="activities.type">النوع</label>
            <select id="activity-type" name="type" class="form-select" required>
              <option value="sports" ${activity?.type === 'sports' ? 'selected' : ''} data-i18n="activities.typeSports">${I18n.t('activities.typeSports')}</option>
              <option value="arts" ${activity?.type === 'arts' ? 'selected' : ''} data-i18n="activities.typeArts">${I18n.t('activities.typeArts')}</option>
              <option value="academic" ${activity?.type === 'academic' ? 'selected' : ''} data-i18n="activities.typeAcademic">${I18n.t('activities.typeAcademic')}</option>
              <option value="social" ${activity?.type === 'social' ? 'selected' : ''} data-i18n="activities.typeSocial">${I18n.t('activities.typeSocial')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="activity-instructor" data-i18n="activities.instructor">${I18n.t('activities.instructor')}</label>
            <input type="text" id="activity-instructor" name="instructor" class="form-input" value="${Utils.escapeHtml(activity?.instructor || '')}" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="activity-schedule" data-i18n="activities.schedule">${I18n.t('activities.schedule')}</label>
            <input type="text" id="activity-schedule" name="schedule" class="form-input" value="${Utils.escapeHtml(activity?.schedule || '')}" placeholder="مثال: الاثنين، الأربعاء - 3:00 م" />
          </div>
          <div class="form-group">
            <label class="form-label" for="activity-location" data-i18n="activities.location">${I18n.t('activities.location')}</label>
            <input type="text" id="activity-location" name="location" class="form-input" value="${Utils.escapeHtml(activity?.location || '')}" />
          </div>
          <div class="form-group">
            <label class="form-label" for="activity-max" data-i18n="activities.maxParticipants">${I18n.t('activities.maxParticipants')}</label>
            <input type="number" id="activity-max" name="maxParticipants" class="form-input" value="${activity?.maxParticipants || 20}" min="1" />
          </div>
          <div class="form-group">
            <label class="form-label" for="activity-status" data-i18n="common.status">${I18n.t('common.status')}</label>
            <select id="activity-status" name="status" class="form-select">
              <option value="active" ${activity?.status === 'active' ? 'selected' : ''} data-i18n="common.active">${I18n.t('common.active')}</option>
              <option value="upcoming" ${activity?.status === 'upcoming' ? 'selected' : ''} data-i18n="activities.upcoming">${I18n.t('activities.upcoming')}</option>
              <option value="completed" ${activity?.status === 'completed' ? 'selected' : ''} data-i18n="activities.completed">${I18n.t('activities.completed')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="activity-description" data-i18n="activities.description">${I18n.t('activities.description')}</label>
            <textarea id="activity-description" name="description" class="form-textarea" rows="3">${Utils.escapeHtml(activity?.description || '')}</textarea>
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: isEdit ? I18n.t('common.save') : I18n.t('common.add'), type: 'primary', action: () => this.saveActivity(activity?.id) }
      ]
    });
  },

  saveActivity(id) {
    const form = document.getElementById('activity-form');
    const name = document.getElementById('activity-name').value.trim();
    const type = document.getElementById('activity-type').value;
    const instructor = document.getElementById('activity-instructor').value.trim();
    const schedule = document.getElementById('activity-schedule').value.trim();
    const location = document.getElementById('activity-location').value.trim();
    const maxParticipants = parseInt(document.getElementById('activity-max').value) || 20;
    const status = document.getElementById('activity-status').value;
    const description = document.getElementById('activity-description').value.trim();

    if (!name || !instructor) {
      Toast.error(I18n.t('activities.requiredFields'));
      return;
    }

    const data = {
      name,
      type,
      instructor,
      schedule,
      location,
      maxParticipants,
      status,
      description,
      participants: id ? ActivitiesData.getById(id).participants : 0
    };

    if (id) {
      ActivitiesData.update(id, data);
      Toast.success(I18n.t('activities.updateSuccess'));
    } else {
      ActivitiesData.add(data);
      Toast.success(I18n.t('activities.addSuccess'));
    }

    Modal.close();
    this.refresh();
  },

  exportCsv() {
    const rows = [['الرقم', 'الاسم', 'النوع', 'المدرب', 'الجدول', 'الموقع', 'المشاركون', 'الحد الأقصى', 'الحالة']];
    ActivitiesData.list.forEach(item => {
      rows.push([item.id, item.name, this._getTypeLabel(item.type), item.instructor, item.schedule, item.location, item.participants, item.maxParticipants, this._getStatusLabel(item.status)]);
    });
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `الأنشطة_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  renderTable() {
    const tbody = document.getElementById('activities-tbody');
    const empty = document.getElementById('activities-empty');
    const pagination = document.getElementById('activities-pagination');
    if (!tbody) return;

    const total = this._filtered.length;
    const start = (this._page - 1) * this._perPage;
    const pageItems = this._filtered.slice(start, start + this._perPage);

    if (!total) {
      tbody.innerHTML = '';
      empty?.removeAttribute('hidden');
      if (pagination) pagination.innerHTML = '';
      return;
    }
    empty?.setAttribute('hidden', '');

    tbody.innerHTML = pageItems.map(item => {
      const typeLabel = this._getTypeLabel(item.type);
      const statusClass = item.status === 'active' ? 'active' : item.status === 'upcoming' ? 'pending' : 'inactive';
      const statusLabel = this._getStatusLabel(item.status);
      const icon = this._getTypeIcon(item.type);
      return `
        <tr>
          <td>
            <div class="table__file-cell">
              <div class="table__file-icon">${icon}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(item.name)}</div>
                <div class="caption">${Utils.escapeHtml(item.id)}</div>
              </div>
            </div>
          </td>
          <td><span class="table__badge">${Utils.escapeHtml(typeLabel)}</span></td>
          <td>${Utils.escapeHtml(item.instructor)}</td>
          <td>${Utils.escapeHtml(item.schedule)}</td>
          <td>${item.participants} / ${item.maxParticipants}</td>
          <td><span class="table__status table__status--${statusClass}">${Utils.escapeHtml(statusLabel)}</span></td>
          <td class="table__cell--actions">
            <div class="btn-group">
              <button type="button" class="btn btn--ghost btn--sm" data-view="${Utils.escapeHtml(item.id)}">${I18n.t('common.view')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-participants="${Utils.escapeHtml(item.id)}">${I18n.t('activities.participants')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-schedule="${Utils.escapeHtml(item.id)}">${I18n.t('activities.practiceSchedule')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-attendance="${Utils.escapeHtml(item.id)}">${I18n.t('activities.attendance')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-edit="${Utils.escapeHtml(item.id)}">${I18n.t('common.edit')}</button>
              <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete="${Utils.escapeHtml(item.id)}">${I18n.t('common.delete')}</button>
            </div>
          </td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-view]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ActivitiesData.getById(btn.getAttribute('data-view'));
        this.viewActivity(item);
      });
    });

    tbody.querySelectorAll('[data-participants]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ActivitiesData.getById(btn.getAttribute('data-participants'));
        this.viewParticipants(item);
      });
    });

    tbody.querySelectorAll('[data-schedule]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ActivitiesData.getById(btn.getAttribute('data-schedule'));
        this.viewSchedule(item);
      });
    });

    tbody.querySelectorAll('[data-attendance]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ActivitiesData.getById(btn.getAttribute('data-attendance'));
        this.viewAttendance(item);
      });
    });

    tbody.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ActivitiesData.getById(btn.getAttribute('data-edit'));
        this.openActivityModal(item);
      });
    });

    tbody.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-delete');
        if (confirm(I18n.t('activities.deleteConfirm'))) {
          ActivitiesData.delete(id);
          Toast.success(I18n.t('activities.deleteSuccess'));
          this.refresh();
        }
      });
    });

    this.renderPagination(total, pagination);
  },

  _getStatusLabel(status) {
    const labels = {
      active: I18n.t('common.active'),
      upcoming: I18n.t('activities.upcoming'),
      completed: I18n.t('activities.completed')
    };
    return labels[status] || status;
  },

  _getDayLabel(day) {
    const labels = {
      Monday: 'الاثنين',
      Tuesday: 'الثلاثاء',
      Wednesday: 'الأربعاء',
      Thursday: 'الخميس',
      Friday: 'الجمعة',
      Saturday: 'السبت',
      Sunday: 'الأحد'
    };
    return labels[day] || day;
  },

  _getTypeLabel(type) {
    const labels = {
      sports: I18n.t('activities.typeSports'),
      arts: I18n.t('activities.typeArts'),
      academic: I18n.t('activities.typeAcademic'),
      social: I18n.t('activities.typeSocial')
    };
    return labels[type] || type;
  },

  _getTypeIcon(type) {
    const icons = {
      sports: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>',
      arts: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 19l7-7 3 3-7 7-3-3z"/><path d="M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z"/><path d="M2 2l7.586 7.586"/><circle cx="11" cy="11" r="2"/></svg>',
      academic: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/></svg>',
      social: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
    };
    return icons[type] || icons.academic;
  },

  viewActivity(item) {
    if (!item) return;
    Modal.open({
      title: item.name,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.id">${I18n.t('activities.id')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.id)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.type">النوع</span>
            <span class="detail-value">${Utils.escapeHtml(this._getTypeLabel(item.type))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.instructor">${I18n.t('activities.instructor')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.instructor)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.schedule">${I18n.t('activities.schedule')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.schedule)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.location">${I18n.t('activities.location')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.location)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.participants">${I18n.t('activities.participants')}</span>
            <span class="detail-value">${item.participants} / ${item.maxParticipants}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="common.status">${I18n.t('common.status')}</span>
            <span class="detail-value">${Utils.escapeHtml(this._getStatusLabel(item.status))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.description">${I18n.t('activities.description')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.description || '—')}</span>
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });
  },

  viewParticipants(item) {
    if (!item) return;
    const participants = ActivitiesData.getParticipants(item.id);
    const participantsList = participants.length ? participants.map(p => `
      <div class="detail-row">
        <span class="detail-label">${Utils.escapeHtml(p.studentName)}</span>
        <span class="detail-value">${new Date(p.joinedAt).toLocaleDateString()}</span>
        <button type="button" class="btn btn--ghost btn--sm btn--danger" data-remove-participant="${Utils.escapeHtml(p.studentId)}">إزالة</button>
      </div>
    `).join('') : '<p class="text-muted">' + I18n.t('activities.noParticipants') + '</p>';

    Modal.open({
      title: `${I18n.t('activities.participants')} - ${item.name}`,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.totalParticipants">${I18n.t('activities.totalParticipants')}</span>
            <span class="detail-value">${item.participants} / ${item.maxParticipants}</span>
          </div>
          <div class="detail-row">
            <button type="button" class="btn btn--primary btn--sm" id="btn-add-participant">${I18n.t('activities.addParticipant')}</button>
          </div>
          <div id="participants-list">
            ${participantsList}
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });

    document.getElementById('btn-add-participant')?.addEventListener('click', () => {
      this.openAddParticipantModal(item);
    });

    document.querySelectorAll('[data-remove-participant]').forEach(btn => {
      btn.addEventListener('click', () => {
        const studentId = btn.getAttribute('data-remove-participant');
        if (confirm(I18n.t('activities.removeParticipantConfirm'))) {
          ActivitiesData.removeParticipant(item.id, studentId);
          Toast.success(I18n.t('activities.removeParticipantSuccess'));
          Modal.close();
          this.viewParticipants(item);
        }
      });
    });
  },

  openAddParticipantModal(activity) {
    const students = StudentsData.list;
    const registeredStudents = ActivitiesData.getParticipants(activity.id).map(p => p.studentId);
    const availableStudents = students.filter(s => !registeredStudents.includes(s.id));

    if (!availableStudents.length) {
      Toast.error(I18n.t('activities.noAvailableStudents'));
      return;
    }

    const studentOptions = availableStudents.map(s => `
      <option value="${Utils.escapeHtml(s.id)}">${Utils.escapeHtml(StudentsData.displayName(s))} (${Utils.escapeHtml(s.grade)}-${Utils.escapeHtml(Utils.sectionLabel(s.section))})</option>
    `).join('');

    Modal.open({
      title: I18n.t('activities.addParticipant'),
      content: `
        <form id="add-participant-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="participant-student" data-i18n="activities.selectStudent">${I18n.t('activities.selectStudent')}</label>
            <select id="participant-student" name="studentId" class="form-select" required>
              <option value="">-- ${I18n.t('common.select')} --</option>
              ${studentOptions}
            </select>
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('common.add'), type: 'primary', action: () => this.addParticipant(activity) }
      ]
    });
  },

  addParticipant(activity) {
    const studentId = document.getElementById('participant-student').value;
    if (!studentId) {
      Toast.error(I18n.t('activities.selectStudentRequired'));
      return;
    }

    const student = StudentsData.getById(studentId);
    if (!student) {
      Toast.error(I18n.t('activities.studentNotFound'));
      return;
    }

    const result = ActivitiesData.addParticipant(activity.id, studentId, StudentsData.displayName(student));
    if (result.success) {
      Toast.success(I18n.t('activities.addParticipantSuccess'));
      Modal.close();
      this.viewParticipants(activity);
    } else {
      Toast.error(result.message);
    }
  },

  viewSchedule(item) {
    if (!item) return;
    const schedules = ActivitiesData.getSchedules(item.id);
    const schedulesList = schedules.length ? schedules.map(s => `
      <div class="detail-row">
        <span class="detail-label">${Utils.escapeHtml(this._getDayLabel(s.day))} - ${Utils.escapeHtml(s.time)}</span>
        <span class="detail-value">${Utils.escapeHtml(s.location || item.location)}</span>
        <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete-schedule="${Utils.escapeHtml(s.id)}">${I18n.t('common.delete')}</button>
      </div>
    `).join('') : '<p class="text-muted">لا توجد مواعيد تدريب</p>';

    Modal.open({
      title: `${I18n.t('activities.practiceSchedule')} - ${item.name}`,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <button type="button" class="btn btn--primary btn--sm" id="btn-add-schedule">${I18n.t('common.add')}</button>
          </div>
          <div id="schedules-list">
            ${schedulesList}
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });

    document.getElementById('btn-add-schedule')?.addEventListener('click', () => {
      this.openAddScheduleModal(item);
    });

    document.querySelectorAll('[data-delete-schedule]').forEach(btn => {
      btn.addEventListener('click', () => {
        const scheduleId = btn.getAttribute('data-delete-schedule');
        if (confirm(I18n.t('activities.deleteConfirm'))) {
          ActivitiesData.deleteSchedule(item.id, scheduleId);
          Toast.success(I18n.t('activities.deleteSuccess'));
          Modal.close();
          this.viewSchedule(item);
        }
      });
    });
  },

  openAddScheduleModal(activity) {
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
    const dayOptions = days.map(d => `<option value="${d}">${this._getDayLabel(d)}</option>`).join('');

    Modal.open({
      title: I18n.t('activities.practiceSchedule'),
      content: `
        <form id="add-schedule-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="schedule-day" data-i18n="activities.day">${I18n.t('activities.day')}</label>
            <select id="schedule-day" name="day" class="form-select" required>
              <option value="">-- ${I18n.t('common.select')} --</option>
              ${dayOptions}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="schedule-time" data-i18n="activities.time">${I18n.t('activities.time')}</label>
            <input type="time" id="schedule-time" name="time" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="schedule-location" data-i18n="activities.location">${I18n.t('activities.location')}</label>
            <input type="text" id="schedule-location" name="location" class="form-input" value="${Utils.escapeHtml(activity.location || '')}" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('common.add'), type: 'primary', action: () => this.addSchedule(activity) }
      ]
    });
  },

  addSchedule(activity) {
    const day = document.getElementById('schedule-day').value;
    const time = document.getElementById('schedule-time').value;
    const location = document.getElementById('schedule-location').value.trim();

    if (!day || !time) {
      Toast.error(I18n.t('activities.requiredFields'));
      return;
    }

    ActivitiesData.addSchedule(activity.id, { day, time, location });
    Toast.success(I18n.t('activities.addSuccess'));
    Modal.close();
    this.viewSchedule(activity);
  },

  viewAttendance(item) {
    if (!item) return;
    const summary = ActivitiesData.getAttendanceSummary(item.id);
    const schedules = ActivitiesData.getSchedules(item.id);

    const schedulesList = schedules.length ? schedules.map(s => {
      const attendance = ActivitiesData.getAttendance(item.id, s.id);
      const attendanceList = attendance.length ? attendance.map(a => `
        <div class="detail-row">
          <span class="detail-label">${Utils.escapeHtml(a.date)}</span>
          <span class="detail-value">${a.presentCount} ${I18n.t('activities.present')} / ${a.absentCount} ${I18n.t('activities.absent')}</span>
        </div>
      `).join('') : '<p class="text-muted">لا توجد سجلات حضور</p>';

      return `
        <div class="detail-row">
          <span class="detail-label">${Utils.escapeHtml(this._getDayLabel(s.day))} - ${Utils.escapeHtml(s.time)}</span>
          <button type="button" class="btn btn--ghost btn--sm" data-mark-attendance="${Utils.escapeHtml(s.id)}">${I18n.t('activities.markAttendance')}</button>
        </div>
        <div class="detail-row">
          <span class="detail-value" style="margin-right: 20px;">
            ${attendanceList}
          </span>
        </div>
      `;
    }).join('') : '<p class="text-muted">لا توجد مواعيد تدريب متاحة</p>';

    Modal.open({
      title: `${I18n.t('activities.attendance')} - ${item.name}`,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.totalSessions">${I18n.t('activities.totalSessions')}</span>
            <span class="detail-value">${summary.total}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.totalPresent">${I18n.t('activities.totalPresent')}</span>
            <span class="detail-value">${summary.present}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.totalAbsent">${I18n.t('activities.totalAbsent')}</span>
            <span class="detail-value">${summary.absent}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="activities.attendanceRate">${I18n.t('activities.attendanceRate')}</span>
            <span class="detail-value">${summary.rate}%</span>
          </div>
          <hr style="margin: 15px 0;">
          ${schedulesList}
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });

    document.querySelectorAll('[data-mark-attendance]').forEach(btn => {
      btn.addEventListener('click', () => {
        const scheduleId = btn.getAttribute('data-mark-attendance');
        this.openMarkAttendanceModal(item, scheduleId);
      });
    });
  },

  openMarkAttendanceModal(activity, scheduleId) {
    const participants = ActivitiesData.getParticipants(activity.id);
    if (!participants.length) {
      Toast.error(I18n.t('activities.noParticipants'));
      return;
    }

    const participantsList = participants.map(p => `
      <div class="form-group">
        <label class="form-label">${Utils.escapeHtml(p.studentName)}</label>
        <div>
          <label style="margin-left: 15px;">
            <input type="radio" name="attendance-${Utils.escapeHtml(p.studentId)}" value="present" checked> ${I18n.t('activities.present')}
          </label>
          <label style="margin-left: 15px;">
            <input type="radio" name="attendance-${Utils.escapeHtml(p.studentId)}" value="absent"> ${I18n.t('activities.absent')}
          </label>
        </div>
      </div>
    `).join('');

    Modal.open({
      title: I18n.t('activities.markAttendance'),
      content: `
        <form id="mark-attendance-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="attendance-date" data-i18n="activities.attendanceDate">${I18n.t('activities.attendanceDate')}</label>
            <input type="date" id="attendance-date" name="date" class="form-input" required value="${new Date().toISOString().split('T')[0]}" />
          </div>
          ${participantsList}
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('activities.markAttendance'), type: 'primary', action: () => this.markAttendance(activity, scheduleId) }
      ]
    });
  },

  markAttendance(activity, scheduleId) {
    const date = document.getElementById('attendance-date').value;
    if (!date) {
      Toast.error(I18n.t('activities.attendanceDateRequired'));
      return;
    }

    const participants = ActivitiesData.getParticipants(activity.id);
    let presentCount = 0;
    let absentCount = 0;

    participants.forEach(p => {
      const status = document.querySelector(`input[name="attendance-${p.studentId}"]:checked`)?.value;
      if (status === 'present') presentCount++;
      else absentCount++;
    });

    ActivitiesData.markAttendance(activity.id, scheduleId, {
      date,
      presentCount,
      absentCount,
      totalParticipants: participants.length
    });

    Toast.success(I18n.t('activities.attendanceSuccess'));
    Modal.close();
    this.viewAttendance(activity);
  },

  renderPagination(total, el) {
    if (!el) return;
    const pages = Math.ceil(total / this._perPage) || 1;
    const from = total ? (this._page - 1) * this._perPage + 1 : 0;
    const to = Math.min(this._page * this._perPage, total);
    let buttons = '';
    for (let i = 1; i <= pages; i++) {
      buttons += `<button class="pagination__btn ${i === this._page ? 'pagination__btn--active' : ''}" data-page="${i}">${i}</button>`;
    }
    el.innerHTML = `<div class="pagination">
      <div class="pagination__info">${I18n.t('common.showing')} ${from}–${to} ${I18n.t('common.of')} ${total}</div>
      <div class="pagination__nav">
        <button class="pagination__btn" data-page="prev" ${this._page <= 1 ? 'disabled' : ''}>${Icons.get('chevron-left', 'icon-sm')}</button>
        ${buttons}
        <button class="pagination__btn" data-page="next" ${this._page >= pages ? 'disabled' : ''}>${Icons.get('chevron-right', 'icon-sm')}</button>
      </div></div>`;
    el.querySelectorAll('[data-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        const p = btn.getAttribute('data-page');
        if (p === 'prev') this._page = Math.max(1, this._page - 1);
        else if (p === 'next') this._page = Math.min(pages, this._page + 1);
        else this._page = Number(p);
        this.renderTable();
      });
    });
  }
};
