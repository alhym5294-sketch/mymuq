/* صفحة السلوك والمكافآت */
const BehaviorPage = {
  init() {
    BehaviorData.init();
    this.renderStats();
    this.renderIncidents();
    this.renderPoints();
    this.renderCertificates();
    this.renderNotifications();
    this.bindEvents();
  },

  renderStats() {
    const stats = BehaviorData.getStats();
    document.getElementById('stat-total').textContent = stats.totalStudents;
    document.getElementById('stat-positive').textContent = stats.positivePoints;
    document.getElementById('stat-negative').textContent = stats.negativePoints;
    document.getElementById('stat-top').textContent = stats.topStudents;
  },

  renderIncidents() {
    const tbody = document.getElementById('incidents-tbody');
    const empty = document.getElementById('incidents-empty');
    const incidents = BehaviorData.incidents;

    if (!incidents.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = incidents.map(inc => {
      const studentName = I18n.isRTL() ? inc.studentNameAr : inc.studentName;
      const typeClass = inc.type === 'positive' ? 'incident-type-badge--positive' : 'incident-type-badge--negative';
      const pointsClass = inc.points > 0 ? 'points-badge--positive' : 'points-badge--negative';
      const typeLabel = I18n.t(`behavior.${inc.incident}`);
      const statusLabel = inc.status === 'resolved' ? I18n.t('behavior.resolved') : I18n.t('common.pending');

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(inc.grade)}-${Utils.escapeHtml(Utils.sectionLabel(inc.section))}</td>
          <td><span class="incident-type-badge ${Utils.escapeHtml(typeClass)}">${typeLabel}</span></td>
          <td>${Utils.escapeHtml(inc.description)}</td>
          <td><span class="points-badge ${Utils.escapeHtml(pointsClass)}">${inc.points > 0 ? '+' : ''}${Utils.escapeHtml(inc.points)}</span></td>
          <td>${Utils.escapeHtml(inc.date)}</td>
          <td>${Utils.escapeHtml(inc.reportedBy)}</td>
          <td><span class="badge badge--${Utils.escapeHtml(inc.status === 'resolved' ? 'success' : 'warning')}">${statusLabel}</span></td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="BehaviorPage.viewIncident(${Utils.jsArg(inc.id)})" title="${I18n.t('behavior.viewDetails')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="BehaviorPage.deleteIncident(${Utils.jsArg(inc.id)})" title="${I18n.t('behavior.deleteIncident')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderPoints() {
    const tbody = document.getElementById('points-tbody');
    const empty = document.getElementById('points-empty');
    const points = BehaviorData.points;

    if (!points.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = points.map(p => {
      const studentName = I18n.isRTL() ? p.studentNameAr : p.studentName;
      const levelLabel = I18n.t(`behavior.${p.level}`);
      const trendClass = p.behaviorTrend === 'improving' ? 'behavior-trend--improving' : 
                        p.behaviorTrend === 'declining' ? 'behavior-trend--declining' : 'behavior-trend--stable';
      const trendLabel = I18n.t(`behavior.${p.behaviorTrend}`);

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(p.grade)}-${Utils.escapeHtml(Utils.sectionLabel(p.section))}</td>
          <td class="text-success">+${Utils.escapeHtml(p.positivePoints)}</td>
          <td class="text-warning">${Utils.escapeHtml(p.negativePoints)}</td>
          <td><strong>${Utils.escapeHtml(p.totalPoints)}</strong></td>
          <td><span class="level-badge ${Utils.escapeHtml(p.level)}">${levelLabel}</span></td>
          <td>
            <div class="badge-container">
              ${p.badges.map(b => `<span class="badge-item">${Utils.escapeHtml(I18n.t(`behavior.${b}`))}</span>`).join('')}
            </div>
          </td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="BehaviorPage.viewStudentPoints(${Utils.jsArg(p.studentId)})" title="${I18n.t('behavior.viewDetails')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderCertificates() {
    const tbody = document.getElementById('certificates-tbody');
    const empty = document.getElementById('certificates-empty');
    const certificates = BehaviorData.certificates;

    if (!certificates.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = certificates.map(cert => {
      const studentName = I18n.isRTL() ? cert.studentNameAr : cert.studentName;
      const typeLabel = I18n.t(`behavior.${cert.type}`);

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(cert.grade)}-${Utils.escapeHtml(Utils.sectionLabel(cert.section))}</td>
          <td>${typeLabel}</td>
          <td>${Utils.escapeHtml(cert.issueDate)}</td>
          <td>${Utils.escapeHtml(cert.issuedBy)}</td>
          <td><span class="badge badge--success">${I18n.t('certificates.issued')}</span></td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="BehaviorPage.printCertificate(${Utils.jsArg(cert.id)})" title="${I18n.t('certificates.print')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderNotifications() {
    const tbody = document.getElementById('notifications-tbody');
    const empty = document.getElementById('notifications-empty');
    const notifications = BehaviorData.notifications;

    if (!notifications.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = notifications.map(notif => {
      const studentName = I18n.isRTL() ? notif.studentNameAr : notif.studentName;
      const typeClass = notif.type === 'positive' ? 'incident-type-badge--positive' : 'incident-type-badge--negative';

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(notif.parentName)}</td>
          <td><span class="incident-type-badge ${Utils.escapeHtml(typeClass)}">${I18n.t(`behavior.${notif.type}`)}</span></td>
          <td>${Utils.escapeHtml(notif.message)}</td>
          <td>${Utils.escapeHtml(notif.sentDate)}</td>
          <td>${I18n.t(`behavior.${notif.method}`)}</td>
          <td><span class="badge badge--success">${I18n.t('behavior.sent')}</span></td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="BehaviorPage.resendNotification(${Utils.jsArg(notif.id)})" title="${I18n.t('behavior.sendNotification')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  bindEvents() {
    document.getElementById('btn-add-incident').addEventListener('click', () => this.showAddIncidentModal());
    document.getElementById('btn-export-behavior').addEventListener('click', () => this.exportData());
  },

  showAddIncidentModal() {
    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('behavior.addIncident')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <form id="incident-form" class="incident-form">
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('behavior.selectStudent')}</label>
            <select id="incident-student" class="form-select" required>
              ${StudentsData.list.map(s => `<option value="${Utils.escapeHtml(s.id)}">${Utils.escapeHtml(I18n.isRTL() ? s.nameAr : s.name)} (${Utils.escapeHtml(s.grade)}-${Utils.escapeHtml(Utils.sectionLabel(s.section))})</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('behavior.selectType')}</label>
            <div class="incident-form__type-selector">
              <div class="incident-type-option incident-type-option--positive" data-type="positive">
                <div class="incident-type-option__icon">👍</div>
                <div class="incident-type-option__label">${I18n.t('behavior.positive')}</div>
              </div>
              <div class="incident-type-option incident-type-option--negative" data-type="negative">
                <div class="incident-type-option__icon">⚠️</div>
                <div class="incident-type-option__label">${I18n.t('behavior.negative')}</div>
              </div>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('behavior.incident')}</label>
            <select id="incident-type" class="form-select" required>
              <option value="incidentPositive">${I18n.t('behavior.incidentPositive')}</option>
              <option value="incidentHelp">${I18n.t('behavior.incidentHelp')}</option>
              <option value="incidentParticipation">${I18n.t('behavior.incidentParticipation')}</option>
              <option value="incidentLeadership">${I18n.t('behavior.incidentLeadership')}</option>
              <option value="incidentCreativity">${I18n.t('behavior.incidentCreativity')}</option>
              <option value="incidentAchievement">${I18n.t('behavior.incidentAchievement')}</option>
              <option value="incidentLate">${I18n.t('behavior.incidentLate')}</option>
              <option value="incidentHomework">${I18n.t('behavior.incidentHomework')}</option>
              <option value="incidentDisruptive">${I18n.t('behavior.incidentDisruptive')}</option>
              <option value="incidentRespect">${I18n.t('behavior.incidentRespect')}</option>
              <option value="incidentBullying">${I18n.t('behavior.incidentBullying')}</option>
              <option value="incidentDishonesty">${I18n.t('behavior.incidentDishonesty')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('behavior.enterPoints')}</label>
            <div class="points-input-group">
              <input type="number" id="incident-points" class="form-input points-input-group__input" value="5" required />
              <span class="points-input-group__label">${I18n.t('behavior.pointsAwarded')}</span>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('behavior.enterDescription')}</label>
            <textarea id="incident-description" class="form-input" rows="3" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('behavior.selectAction')}</label>
            <select id="incident-action" class="form-select">
              <option value="none">${I18n.t('common.all')}</option>
              <option value="verbalWarning">${I18n.t('behavior.verbalWarning')}</option>
              <option value="writtenWarning">${I18n.t('behavior.writtenWarning')}</option>
              <option value="parentMeeting">${I18n.t('behavior.parentMeeting')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" id="incident-notify" class="form-check__input" />
              <span class="form-check__label">${I18n.t('behavior.notifyParent')}</span>
            </label>
          </div>
        </form>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="BehaviorPage.submitIncident()">${I18n.t('common.save')}</button>
      </div>
    `;

    Modal.show(modalHtml);

    // التعامل مع اختيار النوع
    let selectedType = 'positive';
    document.querySelectorAll('.incident-type-option').forEach(option => {
      option.addEventListener('click', () => {
        document.querySelectorAll('.incident-type-option').forEach(o => o.classList.remove('incident-type-option--selected'));
        option.classList.add('incident-type-option--selected');
        selectedType = option.dataset.type;
        const pointsInput = document.getElementById('incident-points');
        pointsInput.value = selectedType === 'positive' ? 5 : -2;
      });
    });

    // تعيين الاختيار الافتراضي
    document.querySelector('.incident-type-option--positive').classList.add('incident-type-option--selected');
  },

  submitIncident() {
    const form = document.getElementById('incident-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const studentId = document.getElementById('incident-student').value;
    const student = StudentsData.getById(studentId);
    const incidentType = document.getElementById('incident-type').value;
    const points = parseInt(document.getElementById('incident-points').value);
    const description = document.getElementById('incident-description').value;
    const actionTaken = document.getElementById('incident-action').value;
    const notifyParent = document.getElementById('incident-notify').checked;

    const incident = {
      studentId,
      studentName: student.name,
      studentNameAr: student.nameAr,
      grade: student.grade,
      section: student.section,
      type: points > 0 ? 'positive' : 'negative',
      incident: incidentType,
      points,
      date: new Date().toISOString().split('T')[0],
      reportedBy: Utils.storage.get('auth').name,
      status: 'pending',
      description,
      actionTaken
    };

    BehaviorData.addIncident(incident);

    if (notifyParent) {
      const notification = {
        studentId,
        studentName: student.name,
        studentNameAr: student.nameAr,
        parentName: student.parent,
        type: points > 0 ? 'positive' : 'negative',
        message: description,
        method: 'sms'
      };
      BehaviorData.sendNotification(notification);
    }

    Modal.close();
    Toast.show('تمت إضافة الواقعة بنجاح', 'success');
    this.renderStats();
    this.renderIncidents();
    this.renderPoints();
  },

  viewIncident(id) {
    const incident = BehaviorData.incidents.find(i => i.id === id);
    if (!incident) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">تفاصيل الواقعة</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="message-detail">
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('students.name')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(I18n.isRTL() ? incident.studentNameAr : incident.studentName)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('students.grade')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(incident.grade)}-${Utils.escapeHtml(Utils.sectionLabel(incident.section))}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('behavior.type')}:</span>
              <span class="message-detail__value">${I18n.t(`behavior.${incident.incident}`)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('behavior.points')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(incident.points)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('behavior.date')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(incident.date)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('behavior.reportedBy')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(incident.reportedBy)}</span>
            </div>
          </div>
          <div class="message-detail__body">
            <strong>${I18n.t('behavior.description')}:</strong>
            <p>${Utils.escapeHtml(incident.description)}</p>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  deleteIncident(id) {
    if (!confirm(I18n.t('behavior.deleteConfirm'))) return;

    BehaviorData.incidents = BehaviorData.incidents.filter(i => i.id !== id);
    Store.behaviorIncidents.save(BehaviorData.incidents);

    Toast.show(I18n.t('behavior.deleteSuccess'), 'success');
    this.renderIncidents();
    this.renderStats();
  },

  viewStudentPoints(studentId) {
    const points = BehaviorData.getPointsByStudent(studentId);
    const incidents = BehaviorData.getIncidentsByStudent(studentId);
    if (!points) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('behavior.studentBehavior')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="behavior-summary">
          <div class="behavior-card">
            <div class="behavior-card__icon behavior-card__icon--positive">
              <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
            </div>
            <div class="behavior-card__content">
              <div class="behavior-card__label">${I18n.t('behavior.positivePoints')}</div>
              <div class="behavior-card__value">+${Utils.escapeHtml(points.positivePoints)}</div>
            </div>
          </div>
          <div class="behavior-card">
            <div class="behavior-card__icon behavior-card__icon--negative">
              <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </div>
            <div class="behavior-card__content">
              <div class="behavior-card__label">${I18n.t('behavior.negativePoints')}</div>
              <div class="behavior-card__value">${Utils.escapeHtml(points.negativePoints)}</div>
            </div>
          </div>
          <div class="behavior-card">
            <div class="behavior-card__icon behavior-card__icon--neutral">
              <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
            </div>
            <div class="behavior-card__content">
              <div class="behavior-card__label">${I18n.t('behavior.totalPoints')}</div>
              <div class="behavior-card__value">${Utils.escapeHtml(points.totalPoints)}</div>
            </div>
          </div>
        </div>
        <div class="points-breakdown">
          <div class="points-breakdown__item">
            <span class="points-breakdown__label">${I18n.t('behavior.level')}</span>
            <span class="level-badge ${Utils.escapeHtml(points.level)}">${I18n.t(`behavior.${points.level}`)}</span>
          </div>
          <div class="points-breakdown__item">
            <span class="points-breakdown__label">${I18n.t('behavior.badges')}</span>
            <div class="badge-container">
              ${points.badges.map(b => `<span class="badge-item">${Utils.escapeHtml(I18n.t(`behavior.${b}`))}</span>`).join('')}
            </div>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  printCertificate(id) {
    Toast.show(I18n.t('behavior.certificateIssued'), 'success');
  },

  resendNotification(id) {
    Toast.show(I18n.t('behavior.notificationSent'), 'success');
  },

  exportData() {
    const data = {
      incidents: BehaviorData.incidents,
      points: BehaviorData.points,
      certificates: BehaviorData.certificates,
      notifications: BehaviorData.notifications
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'بيانات-السلوك.json';
    a.click();
    URL.revokeObjectURL(url);

    Toast.show('تم التصدير بنجاح', 'success');
  }
};
