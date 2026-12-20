/* صفحة الأرشيف — المستندات والسجلات الوظيفية والوسائط */
const ArchivePage = {
  _filtered: [],
  _page: 1,
  _perPage: 10,
  _activeTab: 'documents',

  init() {
    ArchiveData.init();
    this._filtered = [...ArchiveData.list];
    this.renderStats();
    this.renderTable();
    this.bindFilters();
    this.bindTabs();
  },

  refresh() {
    ArchiveData.init();
    this._page = 1;
    const search = document.getElementById('archive-search');
    const category = document.getElementById('filter-category');
    const year = document.getElementById('filter-year');
    const q = (search?.value || '').toLowerCase().trim();
    this._filtered = ArchiveData.list.filter(item => {
      const matchQ = !q || [item.fileName, item.description, item.uploadedBy].some(v => (v || '').toLowerCase().includes(q));
      const matchCat = !category?.value || item.category === category.value;
      const matchYear = !year?.value || item.year === year.value;
      const matchTab = this._filterByTab(item);
      return matchQ && matchCat && matchYear && matchTab;
    });
    this.renderStats();
    this.renderTable();
  },

  _filterByTab(item) {
    if (this._activeTab === 'documents') return item.category === 'documents';
    if (this._activeTab === 'employment') return item.category === 'employment';
    if (this._activeTab === 'media') return item.category === 'images' || item.category === 'videos';
    return true;
  },

  renderStats() {
    const stats = ArchiveData.getStats();
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-documents', stats.documents);
    set('stat-employment', stats.employment);
    set('stat-media', stats.media);
    set('stat-storage', stats.storage + ' ميغابايت');
  },

  bindFilters() {
    const search = document.getElementById('archive-search');
    const category = document.getElementById('filter-category');
    const year = document.getElementById('filter-year');

    const apply = Utils.debounce(() => this.refresh(), 200);
    [search, category, year].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-upload-archive')?.addEventListener('click', () => {
      this.openUploadModal();
    });

    document.getElementById('btn-export-archive')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  bindTabs() {
    const tabs = document.querySelectorAll('[data-tab]');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        tabs.forEach(t => t.classList.remove('tabs__tab--active'));
        tab.classList.add('tabs__tab--active');
        this._activeTab = tab.getAttribute('data-tab');
        this.refresh();
      });
    });
  },

  openUploadModal() {
    const modal = Modal.open({
      title: I18n.t('archive.uploadTitle'),
      content: `
        <form id="upload-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="file-name" data-i18n="archive.fileName">${I18n.t('archive.fileName')}</label>
            <input type="text" id="file-name" name="fileName" class="form-input" required />
            <div class="form-error" id="file-name-error" hidden></div>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="file-category" data-i18n="archive.category">${I18n.t('archive.category')}</label>
            <select id="file-category" name="category" class="form-select" required>
              <option value="documents" data-i18n="archive.categoryDocuments">${I18n.t('archive.categoryDocuments')}</option>
              <option value="employment" data-i18n="archive.categoryEmployment">${I18n.t('archive.categoryEmployment')}</option>
              <option value="images" data-i18n="archive.categoryImages">${I18n.t('archive.categoryImages')}</option>
              <option value="videos" data-i18n="archive.categoryVideos">${I18n.t('archive.categoryVideos')}</option>
            </select>
            <div class="form-error" id="file-category-error" hidden></div>
          </div>
          <div class="form-group">
            <label class="form-label" for="file-type" data-i18n="archive.fileType">${I18n.t('archive.fileType')}</label>
            <select id="file-type" name="fileType" class="form-select">
              <option value="pdf">مستند</option>
              <option value="docx">مستند نصي</option>
              <option value="xlsx">جدول بيانات</option>
              <option value="jpg">صورة</option>
              <option value="png">صورة</option>
              <option value="mp4">فيديو</option>
              <option value="zip">ملف مضغوط</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="file-size" data-i18n="archive.fileSize">${I18n.t('archive.fileSize')}</label>
            <input type="text" id="file-size" name="fileSize" class="form-input" placeholder="مثال: 2.5 ميغابايت" />
          </div>
          <div class="form-group">
            <label class="form-label" for="file-year" data-i18n="archive.year">${I18n.t('archive.year')}</label>
            <select id="file-year" name="year" class="form-select">
              <option value="2024">2024</option>
              <option value="2023">2023</option>
              <option value="2022">2022</option>
              <option value="2021">2021</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="file-description" data-i18n="archive.description">${I18n.t('archive.description')}</label>
            <textarea id="file-description" name="description" class="form-textarea" rows="3"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label" for="file-upload" data-i18n="archive.uploadFile">${I18n.t('archive.uploadFile')}</label>
            <input type="file" id="file-upload" name="file" class="form-input" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('common.save'), type: 'primary', action: () => this.saveUpload() }
      ]
    });
  },

  _formatBytes(bytes) {
    if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' ميغابايت';
    if (bytes >= 1024) return Math.round(bytes / 1024) + ' كيلوبايت';
    return bytes + ' بايت';
  },

  _mimeFor(fileType) {
    return {
      pdf: 'application/pdf', docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      jpg: 'image/jpeg', png: 'image/png', mp4: 'video/mp4', zip: 'application/zip'
    }[fileType] || 'application/octet-stream';
  },

  saveUpload() {
    const fileName = document.getElementById('file-name').value.trim();
    const category = document.getElementById('file-category').value;
    const fileType = document.getElementById('file-type').value;
    const year = document.getElementById('file-year').value;
    const description = document.getElementById('file-description').value.trim();
    const fileInput = document.getElementById('file-upload');
    const file = fileInput?.files?.[0] || null;

    if (!fileName) {
      Toast.error(I18n.t('archive.fileNameRequired'));
      return;
    }

    const auth = Utils.storage.get('auth') || {};
    const base = {
      fileName,
      category,
      fileType,
      year,
      description,
      uploadedBy: auth.name || 'مدير النظام',
      uploadDate: new Date().toISOString().split('T')[0]
    };

    const MAX_BYTES = 2 * 1024 * 1024;
    const finish = (extra = {}) => {
      ArchiveData.add({ ...base, ...extra });
      Modal.close();
      Toast.success(I18n.t('archive.uploadSuccess'));
      this.refresh();
    };

    if (file && file.size <= MAX_BYTES) {
      const reader = new FileReader();
      reader.onload = () => finish({
        fileSize: this._formatBytes(file.size),
        mime: file.type || this._mimeFor(fileType),
        content: reader.result
      });
      reader.onerror = () => { Toast.error(I18n.t('backup.restoreFailed')); };
      reader.readAsDataURL(file);
    } else {
      if (file && file.size > MAX_BYTES) Toast.warning(I18n.t('archive.fileTooLarge'));
      finish({ fileSize: file ? this._formatBytes(file.size) : (document.getElementById('file-size')?.value || 'غير معروف') });
    }
  },

  _dataUrlToBlob(dataUrl, mime) {
    const b64 = String(dataUrl).split(',')[1] || '';
    const bin = atob(b64);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return new Blob([arr], { type: mime || 'application/octet-stream' });
  },

  downloadItem(item) {
    if (!item) return;
    let blob, name;
    if (item.content) {
      blob = this._dataUrlToBlob(item.content, item.mime || this._mimeFor(item.fileType));
      name = item.fileName;
      Toast.success(I18n.t('archive.downloadDone'));
    } else {
      const meta = [
        `المستند: ${item.fileName}`, `الفئة: ${this._getCategoryLabel(item.category)}`,
        `النوع: ${item.fileType}`, `الحجم: ${item.fileSize}`, `رفع بواسطة: ${item.uploadedBy}`,
        `تاريخ الرفع: ${item.uploadDate}`, `السنة: ${item.year}`, `الوصف: ${item.description || '-'}`
      ].join('\n');
      blob = new Blob([meta], { type: 'text/plain;charset=utf-8' });
      name = `${item.fileName}.info.txt`;
      Toast.warning(I18n.t('archive.downloadNoContent'));
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    URL.revokeObjectURL(a.href);
  },

  exportCsv() {
    const rows = [['الرقم', 'اسم الملف', 'الفئة', 'النوع', 'الحجم', 'تم الرفع بواسطة', 'تاريخ الرفع', 'السنة', 'الوصف']];
    ArchiveData.list.forEach(item => {
      rows.push([item.id, item.fileName, this._getCategoryLabel(item.category), this._getFileTypeIdLabel(item.fileType), item.fileSize, item.uploadedBy, item.uploadDate, item.year, item.description]);
    });
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `الأرشيف_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  renderTable() {
    const tbody = document.getElementById('archive-tbody');
    const empty = document.getElementById('archive-empty');
    const pagination = document.getElementById('archive-pagination');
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
      const categoryLabel = this._getCategoryLabel(item.category);
      const icon = this._getFileIcon(item.fileType);
      return `
        <tr>
          <td>
            <div class="table__file-cell">
              <div class="table__file-icon">${icon}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(item.fileName)}</div>
                <div class="caption">${Utils.escapeHtml(item.id)}</div>
              </div>
            </div>
          </td>
          <td><span class="table__badge">${Utils.escapeHtml(categoryLabel)}</span></td>
          <td><span class="table__type">${Utils.escapeHtml(this._getFileTypeIdLabel(item.fileType))}</span></td>
          <td>${Utils.escapeHtml(item.fileSize)}</td>
          <td>${Utils.escapeHtml(item.uploadedBy)}</td>
          <td>${Utils.escapeHtml(item.uploadDate)}</td>
          <td class="table__cell--actions">
            <div class="btn-group">
              <button type="button" class="btn btn--ghost btn--sm" data-view="${Utils.escapeHtml(item.id)}">${I18n.t('common.view')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-download="${Utils.escapeHtml(item.id)}">${I18n.t('archive.download')}</button>
              <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete="${Utils.escapeHtml(item.id)}">${I18n.t('common.delete')}</button>
            </div>
          </td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-view]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = ArchiveData.getById(btn.getAttribute('data-view'));
        this.viewItem(item);
      });
    });

    tbody.querySelectorAll('[data-download]').forEach(btn => {
      btn.addEventListener('click', () => {
        this.downloadItem(ArchiveData.getById(btn.getAttribute('data-download')));
      });
    });

    tbody.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-delete');
        if (confirm(I18n.t('archive.deleteConfirm'))) {
          ArchiveData.delete(id);
          Toast.success(I18n.t('archive.deleteSuccess'));
          this.refresh();
        }
      });
    });

    this.renderPagination(total, pagination);
  },

  _getCategoryLabel(category) {
    const labels = {
      documents: I18n.t('archive.categoryDocuments'),
      employment: I18n.t('archive.categoryEmployment'),
      images: I18n.t('archive.categoryImages'),
      videos: I18n.t('archive.categoryVideos')
    };
    return labels[category] || category;
  },

  _getFileTypeIdLabel(type) {
    const labels = {
      pdf: I18n.t('archive.fileTypeIdPdf'),
      docx: I18n.t('archive.fileTypeIdDocx'),
      xlsx: I18n.t('archive.fileTypeIdXlsx'),
      jpg: I18n.t('archive.fileTypeIdJpg'),
      png: I18n.t('archive.fileTypeIdPng'),
      mp4: I18n.t('archive.fileTypeIdMp4'),
      zip: I18n.t('archive.fileTypeIdZip')
    };
    return labels[type] || type;
  },

  _getFileIcon(fileType) {
    const icons = {
      pdf: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
      docx: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
      xlsx: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M8 13h8"/><path d="M8 17h8"/><path d="M8 9h8"/></svg>',
      jpg: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
      png: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
      mp4: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>',
      zip: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>'
    };
    return icons[fileType] || icons.pdf;
  },

  viewItem(item) {
    if (!item) return;
    Modal.open({
      title: item.fileName,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.id">${I18n.t('archive.id')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.id)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.category">${I18n.t('archive.category')}</span>
            <span class="detail-value">${Utils.escapeHtml(this._getCategoryLabel(item.category))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.fileType">${I18n.t('archive.fileType')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.fileType.toUpperCase())}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.fileSize">${I18n.t('archive.fileSize')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.fileSize)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.uploadedBy">${I18n.t('archive.uploadedBy')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.uploadedBy)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.uploadDate">${I18n.t('archive.uploadDate')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.uploadDate)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.year">${I18n.t('archive.year')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.year)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="archive.description">${I18n.t('archive.description')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.description || '—')}</span>
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() },
        { label: I18n.t('archive.download'), type: 'primary', action: () => { Modal.close(); this.downloadItem(item); } }
      ]
    });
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
