/* صفحة القبولات */
const AdmissionsPage = {
  init() {
    this.renderPipeline();
    this.bindActions();
  },

  renderPipeline() {
    const stages = [
      { id: 'new', label: 'admissions.stageNew' },
      { id: 'review', label: 'admissions.stageReview' },
      { id: 'interview', label: 'admissions.stageInterview' },
      { id: 'accepted', label: 'admissions.stageAccepted' }
    ];

    const container = document.getElementById('admissions-pipeline');
    if (!container) return;

    container.innerHTML = stages.map(stage => {
      const items = StudentsData.admissions.filter(a => a.stage === stage.id);
      return `
        <div class="pipeline__col">
          <div class="pipeline__title">
            <span data-i18n="${stage.label}">${I18n.t(stage.label)}</span>
            <span class="pipeline__count">${items.length}</span>
          </div>
          ${items.map(a => `
            <div class="pipeline__card" data-id="${Utils.escapeHtml(a.id)}">
              <div class="pipeline__card-name">${Utils.escapeHtml(I18n.isRTL() ? a.nameAr : a.name)}</div>
              <div class="pipeline__card-meta">${I18n.t('students.grade')} ${Utils.escapeHtml(a.grade)} · ${Utils.escapeHtml(a.date)}</div>
              <div class="pipeline__card-meta">${Utils.escapeHtml(I18n.isRTL() ? (a.parentAr || a.parent) : a.parent)} · <span dir="ltr">${Utils.escapeHtml(a.phone)}</span></div>
            </div>
          `).join('') || `<div class="empty-state empty-state--compact"><p class="caption" data-i18n="common.noData">${I18n.t('common.noData')}</p></div>`}
        </div>
      `;
    }).join('');
  },

  bindActions() {
    document.getElementById('btn-new-admission')?.addEventListener('click', () => {
      Modal.open({
        title: I18n.t('admissions.newApplication'),
        size: 'lg',
        content: `
          <div class="form-group">
            <label class="form-label form-label--required" data-i18n="students.name">${I18n.t('students.name')}</label>
            <input class="form-input" id="adm-name" />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" data-i18n="students.grade">${I18n.t('students.grade')}</label>
            <select class="form-select" id="adm-grade">
              ${[1,2,3,4,5,6,7,8,9,10,11,12].map(g => `<option value="${g}">${g}</option>`).join('')}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" data-i18n="students.parent">${I18n.t('students.parent')}</label>
            <input class="form-input" id="adm-parent" />
          </div>
          <div class="form-group">
            <label class="form-label" data-i18n="students.phone">${I18n.t('students.phone')}</label>
            <input class="form-input" id="adm-phone" dir="ltr" />
          </div>
        `,
        footer: `
          <button class="btn btn--secondary" data-action="cancel">${I18n.t('common.cancel')}</button>
          <button class="btn btn--primary" data-action="save">${I18n.t('common.submit')}</button>
        `
      });

      const overlay = Modal._activeModal;
      overlay?.querySelector('[data-action="cancel"]')?.addEventListener('click', () => Modal.close());
      overlay?.querySelector('[data-action="save"]')?.addEventListener('click', () => {
        Toast.success(I18n.t('admissions.submitted'));
        Modal.close();
      });
    });
  }
};
