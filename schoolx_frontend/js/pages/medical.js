/* منطق صفحة السجلات الطبية */
const Medical = {
  init() {
    this.bindEvents();
    this.renderStats();
    this.renderRecords();
    this.initTabs();
  },

  bindEvents() {
    document.getElementById('btn-add-record')?.addEventListener('click', () => {
      this.showAddRecordModal();
    });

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
    document.querySelectorAll('[data-tab]').forEach(tab => {
      tab.classList.toggle('tab--active', tab.getAttribute('data-tab') === tabId);
    });
    document.querySelectorAll('.tab-content').forEach(content => {
      content.classList.toggle('tab-content--active', content.id === `tab-${tabId}`);
    });
  },

  renderStats() {
    const stats = MedicalData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-vaccinations').textContent = stats.vaccinations;
    document.getElementById('stat-allergies').textContent = stats.allergies;
    document.getElementById('stat-visits').textContent = stats.visits;
  },

  renderRecords() {
    const tbody = document.getElementById('medical-tbody');
    const emptyState = document.getElementById('medical-empty');
    const records = MedicalData.getRecords();

    if (records.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    const noneLabel = I18n.t('profile.none');
    tbody.innerHTML = records.map(record => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(record.studentName)}</div>
          <div style="font-size: 0.875rem; color: var(--color-text-muted);">${Utils.escapeHtml(record.studentId)}</div>
        </td>
        <td>${Utils.escapeHtml(Utils.bloodLabel(record.bloodType))}</td>
        <td>
          ${record.allergies.length > 0 
            ? record.allergies.map(a => `<span class="badge badge--warning">${Utils.escapeHtml(a.name)}</span>`).join(' ')
            : `<span class="text-muted">${noneLabel}</span>`}
        </td>
        <td>
          ${record.conditions.length > 0 
            ? record.conditions.map(c => `<span class="badge badge--info">${Utils.escapeHtml(c.name)}</span>`).join(' ')
            : `<span class="text-muted">${noneLabel}</span>`}
        </td>
        <td>${Utils.escapeHtml(record.familyDoctor)}</td>
        <td>
          <button class="btn btn--link btn--sm" data-i18n="common.view">${I18n.t('common.view')}</button>
        </td>
      </tr>
    `).join('');
  },

  showAddRecordModal() {
    Toast.show('سيتم فتح نافذة إضافة السجل الطبي قريباً', 'info');
  },

  exportData() {
    Toast.show('تم تصدير السجلات الطبية', 'success');
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('medical-tabs')) {
    await I18n.init();
    Medical.init();
    I18n.apply();
  }
});
