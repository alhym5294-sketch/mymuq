/* صفحة الصحة المدرسية */
const HealthPage = {
  init() {
    HealthData.init();
    this.renderStats();
    this.renderVisits();
    this.renderRecords();
    this.renderVaccinations();
    this.renderMedications();
    this.bindEvents();
  },

  renderStats() {
    const stats = HealthData.getStats();
    document.getElementById('stat-total').textContent = stats.totalStudents;
    document.getElementById('stat-visits').textContent = stats.visitsThisMonth;
    document.getElementById('stat-alerts').textContent = stats.medicalAlerts;
    document.getElementById('stat-vaccinations').textContent = stats.vaccinationsDue;
  },

  renderVisits() {
    const tbody = document.getElementById('visits-tbody');
    const empty = document.getElementById('visits-empty');
    const visits = HealthData.visits;

    if (!visits.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = visits.map(visit => {
      const studentName = I18n.isRTL() ? visit.studentNameAr : visit.studentName;
      const typeClass = visit.type === 'routine' ? 'visit-type-badge--routine' : 
                       visit.type === 'illness' ? 'visit-type-badge--illness' :
                       visit.type === 'injury' ? 'visit-type-badge--injury' : 'visit-type-badge--emergency';
      const typeLabel = this.getVisitTypeLabel(visit.type);
      const reasonLabel = this.getReasonLabel(visit.reason);

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(visit.grade)}-${Utils.sectionLabel(visit.section)}</td>
          <td><span class="visit-type-badge ${typeClass}">${Utils.escapeHtml(typeLabel)}</span></td>
          <td>${Utils.escapeHtml(reasonLabel)}</td>
          <td>${Utils.escapeHtml(visit.diagnosis)}</td>
          <td>${Utils.escapeHtml(visit.visitDate)}</td>
          <td>${Utils.escapeHtml(visit.nurse)}</td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="HealthPage.viewVisit(${Utils.jsArg(visit.id)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderRecords() {
    const tbody = document.getElementById('records-tbody');
    const empty = document.getElementById('records-empty');
    const records = HealthData.records;

    if (!records.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = records.map(record => {
      const studentName = I18n.isRTL() ? record.studentNameAr : record.studentName;
      const noneLabel = I18n.t('profile.none');
      const allergiesHtml = record.allergies && record.allergies !== 'None' 
        ? `<span class="allergy-tag">${Utils.escapeHtml(record.allergies)}</span>` 
        : `<span class="text-muted">${noneLabel}</span>`;
      const conditionsHtml = record.conditions && record.conditions !== 'None'
        ? `<span class="condition-tag">${Utils.escapeHtml(record.conditions)}</span>`
        : `<span class="text-muted">${noneLabel}</span>`;

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(record.grade)}-${Utils.sectionLabel(record.section)}</td>
          <td>${Utils.bloodLabel(record.bloodType)}</td>
          <td>${allergiesHtml}</td>
          <td>${conditionsHtml}</td>
          <td>${Utils.escapeHtml(record.emergencyContact)}</td>
          <td>${Utils.escapeHtml(record.lastCheckup)}</td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="HealthPage.viewRecord(${Utils.jsArg(record.studentId)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderVaccinations() {
    const tbody = document.getElementById('vaccinations-tbody');
    const empty = document.getElementById('vaccinations-empty');
    const vaccinations = HealthData.vaccinations;

    if (!vaccinations.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = vaccinations.map(vac => {
      const studentName = I18n.isRTL() ? vac.studentNameAr : vac.studentName;
      const statusClass = vac.status === 'complete' ? 'vaccination-status--complete' :
                         vac.status === 'partial' ? 'vaccination-status--partial' :
                         vac.status === 'due' ? 'vaccination-status--due' : 'vaccination-status--overdue';
      const statusLabel = I18n.t(`health.${vac.status}`);

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(vac.grade)}-${Utils.sectionLabel(vac.section)}</td>
          <td>${Utils.escapeHtml(vac.vaccine)}</td>
          <td>${Utils.escapeHtml(vac.dose)}</td>
          <td>${Utils.escapeHtml(vac.administeredDate)}</td>
          <td>${Utils.escapeHtml(vac.nextDose)}</td>
          <td><span class="vaccination-status ${statusClass}">${statusLabel}</span></td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="HealthPage.viewVaccination(${Utils.jsArg(vac.id)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  renderMedications() {
    const tbody = document.getElementById('medications-tbody');
    const empty = document.getElementById('medications-empty');
    const medications = HealthData.medications;

    if (!medications.length) {
      tbody.innerHTML = '';
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    tbody.innerHTML = medications.map(med => {
      const studentName = I18n.isRTL() ? med.studentNameAr : med.studentName;
      const typeLabel = I18n.t(`health.${med.type}`);

      return `
        <tr>
          <td>${Utils.escapeHtml(studentName)}</td>
          <td>${Utils.escapeHtml(med.medication)}</td>
          <td>${Utils.escapeHtml(med.dosage)}</td>
          <td>${Utils.escapeHtml(med.frequency)}</td>
          <td>${Utils.escapeHtml(med.startDate)}</td>
          <td>${Utils.escapeHtml(med.endDate)}</td>
          <td>${Utils.escapeHtml(med.prescribedBy)}</td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="HealthPage.viewMedication(${Utils.jsArg(med.id)})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  },

  bindEvents() {
    document.getElementById('btn-add-visit').addEventListener('click', () => this.showAddVisitModal());
    document.getElementById('btn-export-health').addEventListener('click', () => this.exportData());
  },

  showAddVisitModal() {
    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('health.addVisit')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <form id="visit-form" class="incident-form">
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('students.name')}</label>
            <select id="visit-student" class="form-select" required>
              ${StudentsData.list.map(s => `<option value="${Utils.escapeHtml(s.id)}">${Utils.escapeHtml(I18n.isRTL() ? s.nameAr : s.name)} (${Utils.escapeHtml(s.grade)}-${Utils.sectionLabel(s.section)})</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('health.visitType')}</label>
            <select id="visit-type" class="form-select" required>
              <option value="routine">${I18n.t('health.routineCheckup')}</option>
              <option value="illness">${I18n.t('health.illness')}</option>
              <option value="injury">${I18n.t('health.injury')}</option>
              <option value="emergency">${I18n.t('health.emergency')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('health.reason')}</label>
            <input type="text" id="visit-reason" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('health.diagnosis')}</label>
            <input type="text" id="visit-diagnosis" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('health.symptoms')}</label>
            <textarea id="visit-symptoms" class="form-input" rows="2"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">${I18n.t('health.treatment')}</label>
            <textarea id="visit-treatment" class="form-input" rows="2" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('health.notes')}</label>
            <textarea id="visit-notes" class="form-input" rows="2"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('health.followUp')}</label>
            <input type="date" id="visit-followup" class="form-input" />
          </div>
        </form>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="HealthPage.submitVisit()">${I18n.t('common.save')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitVisit() {
    const form = document.getElementById('visit-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const studentId = document.getElementById('visit-student').value;
    const student = StudentsData.getById(studentId);
    const type = document.getElementById('visit-type').value;
    const reason = document.getElementById('visit-reason').value;
    const diagnosis = document.getElementById('visit-diagnosis').value;
    const symptoms = document.getElementById('visit-symptoms').value;
    const treatment = document.getElementById('visit-treatment').value;
    const notes = document.getElementById('visit-notes').value;
    const followUp = document.getElementById('visit-followup').value;

    const visit = {
      studentId,
      studentName: student.name,
      studentNameAr: student.nameAr,
      grade: student.grade,
      section: student.section,
      type,
      reason,
      diagnosis,
      symptoms,
      treatment,
      visitDate: new Date().toISOString().split('T')[0],
      nurse: Utils.storage.get('auth').name,
      notes,
      followUp
    };

    HealthData.addVisit(visit);
    Modal.close();
    Toast.show('تم الحفظ بنجاح', 'success');
    this.renderStats();
    this.renderVisits();
  },

  viewVisit(id) {
    const visit = HealthData.visits.find(v => v.id === id);
    if (!visit) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">تفاصيل الزيارة</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="message-detail">
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('students.name')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(I18n.isRTL() ? visit.studentNameAr : visit.studentName)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.visitType')}:</span>
              <span class="message-detail__value">${this.getVisitTypeLabel(visit.type)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.reason')}:</span>
              <span class="message-detail__value">${this.getReasonLabel(visit.reason)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.visitDate')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(visit.visitDate)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.nurse')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(visit.nurse)}</span>
            </div>
          </div>
          <div class="message-detail__body">
            <strong>${I18n.t('health.diagnosis')}:</strong>
            <p>${Utils.escapeHtml(visit.diagnosis)}</p>
            <strong>${I18n.t('health.treatment')}:</strong>
            <p>${Utils.escapeHtml(visit.treatment)}</p>
            ${visit.notes ? `<strong>${I18n.t('health.notes')}:</strong><p>${Utils.escapeHtml(visit.notes)}</p>` : ''}
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  viewRecord(studentId) {
    const record = HealthData.getRecordByStudent(studentId);
    if (!record) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('health.records')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="medical-record-card">
          <div class="medical-record-card__header">
            <div class="medical-record-card__title">${Utils.escapeHtml(I18n.isRTL() ? record.studentNameAr : record.studentName)}</div>
            <div class="medical-record-card__vitals">
              <div class="vital-item">
                <span class="vital-item__label">${I18n.t('health.height')}</span>
                <span class="vital-item__value">${Utils.escapeHtml(record.height)}</span>
              </div>
              <div class="vital-item">
                <span class="vital-item__label">${I18n.t('health.weight')}</span>
                <span class="vital-item__value">${Utils.escapeHtml(record.weight)}</span>
              </div>
              <div class="vital-item">
                <span class="vital-item__label">${I18n.t('health.bmi')}</span>
                <span class="vital-item__value">${Utils.escapeHtml(record.bmi)}</span>
              </div>
            </div>
          </div>
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.bloodType')}:</span>
              <span class="message-detail__value">${Utils.bloodLabel(record.bloodType)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.allergies')}:</span>
              <span class="message-detail__value">${record.allergies === 'None' ? I18n.t('profile.none') : Utils.escapeHtml(record.allergies)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.conditions')}:</span>
              <span class="message-detail__value">${record.conditions === 'None' ? I18n.t('profile.none') : Utils.escapeHtml(record.conditions)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.emergencyContact')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(record.emergencyContact)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.lastCheckup')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(record.lastCheckup)}</span>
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

  viewVaccination(id) {
    const vaccination = HealthData.vaccinations.find(v => v.id === id);
    if (!vaccination) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('health.vaccinations')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="message-detail">
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('students.name')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(I18n.isRTL() ? vaccination.studentNameAr : vaccination.studentName)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.vaccine')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(vaccination.vaccine)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.dose')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(vaccination.dose)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.administeredDate')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(vaccination.administeredDate)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.nextDose')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(vaccination.nextDose)}</span>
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

  viewMedication(id) {
    const medication = HealthData.medications.find(m => m.id === id);
    if (!medication) return;

    const modalHtml = `
      <div class="modal-header">
        <h3 class="modal-title">${I18n.t('health.medications')}</h3>
        <button class="btn btn--icon btn--ghost" onclick="Modal.close()">
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal-body">
        <div class="message-detail">
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('students.name')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(I18n.isRTL() ? medication.studentNameAr : medication.studentName)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.medication')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.medication)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.dosage')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.dosage)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.frequency')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.frequency)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.startDate')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.startDate)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.endDate')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.endDate)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">${I18n.t('health.prescribedBy')}:</span>
              <span class="message-detail__value">${Utils.escapeHtml(medication.prescribedBy)}</span>
            </div>
          </div>
          ${medication.notes ? `<div class="message-detail__body"><strong>${I18n.t('health.notes')}:</strong><p>${Utils.escapeHtml(medication.notes)}</p></div>` : ''}
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn--secondary" onclick="Modal.close()">${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  exportData() {
    const data = {
      visits: HealthData.visits,
      records: HealthData.records,
      vaccinations: HealthData.vaccinations,
      medications: HealthData.medications
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'بيانات-الصحة.json';
    a.click();
    URL.revokeObjectURL(url);

    Toast.show('تم تصدير البيانات بنجاح', 'success');
  },

  getVisitTypeLabel(type) {
    const labels = {
      routine: I18n.t('health.routineCheckup'),
      illness: I18n.t('health.illness'),
      injury: I18n.t('health.injury'),
      emergency: I18n.t('health.emergency')
    };
    return labels[type] || type;
  },

  getReasonLabel(reason) {
    const key = `health.${reason}`;
    const label = I18n.t(key);
    return label === key ? reason : label;
  }
};
