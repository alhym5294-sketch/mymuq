window.FileManagement = (function(){
  const STORAGE_KEY = 'files';
  const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB
  const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/gif', 'application/pdf', 'text/plain'];
  
  const getFiles = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveFiles = (files) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(files));
  };
  
  const uploadFile = (file, metadata = {}) => {
    return new Promise((resolve, reject) => {
      if (!file) {
        reject(new Error('لا يوجد ملف'));
        return;
      }
      
      if (file.size > MAX_FILE_SIZE) {
        reject(new Error('حجم الملف يتجاوز الحد المسموح (10MB)'));
        return;
      }
      
      if (!ALLOWED_TYPES.includes(file.type)) {
        reject(new Error('نوع الملف غير مدعوم'));
        return;
      }
      
      const reader = new FileReader();
      reader.onload = (e) => {
        const files = getFiles();
        
        const newFile = {
          id: Date.now() + Math.random().toString(36).slice(2, 9),
          name: file.name,
          type: file.type,
          size: file.size,
          data: e.target.result,
          category: metadata.category || 'general',
          patientId: metadata.patientId || null,
          staffId: metadata.staffId || null,
          description: metadata.description || '',
          tags: metadata.tags || [],
          uploadedAt: Date.now(),
          uploadedBy: metadata.uploadedBy || null
        };
        
        files.push(newFile);
        saveFiles(files);
        
        resolve(newFile);
      };
      
      reader.onerror = () => {
        reject(new Error('فشل في قراءة الملف'));
      };
      
      reader.readAsDataURL(file);
    });
  };
  
  const getFilesByPatient = (patientId) => {
    const files = getFiles();
    return files.filter(f => f.patientId === patientId);
  };
  
  const getFilesByCategory = (category) => {
    const files = getFiles();
    return files.filter(f => f.category === category);
  };
  
  const getFilesByTag = (tag) => {
    const files = getFiles();
    return files.filter(f => f.tags && f.tags.includes(tag));
  };
  
  const getFileById = (fileId) => {
    const files = getFiles();
    return files.find(f => f.id === fileId) || null;
  };
  
  const updateFile = (fileId, updates) => {
    const files = getFiles();
    const index = files.findIndex(f => f.id === fileId);
    
    if (index === -1) return null;
    
    files[index] = {
      ...files[index],
      ...updates,
      updatedAt: Date.now()
    };
    
    saveFiles(files);
    return files[index];
  };
  
  const deleteFile = (fileId) => {
    const files = getFiles();
    const filtered = files.filter(f => f.id !== fileId);
    saveFiles(filtered);
  };
  
  const searchFiles = (query, filters = {}) => {
    let files = getFiles();
    
    if (filters.patientId) {
      files = files.filter(f => f.patientId === filters.patientId);
    }
    
    if (filters.category) {
      files = files.filter(f => f.category === filters.category);
    }
    
    if (filters.tag) {
      files = files.filter(f => f.tags && f.tags.includes(filters.tag));
    }
    
    if (query) {
      const lowerQuery = query.toLowerCase();
      files = files.filter(f => 
        f.name.toLowerCase().includes(lowerQuery) ||
        f.description.toLowerCase().includes(lowerQuery)
      );
    }
    
    return files.sort((a, b) => b.uploadedAt - a.uploadedAt);
  };
  
  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };
  
  const getFileIcon = (type) => {
    if (type.startsWith('image/')) return '🖼️';
    if (type === 'application/pdf') return '📄';
    if (type.startsWith('text/')) return '📝';
    return '📎';
  };
  
  const renderFileUploader = (container, onUpload, options = {}) => {
    container.innerHTML = '';
    
    const uploader = document.createElement('div');
    uploader.className = 'file-uploader';
    
    uploader.innerHTML = `
      <div class="upload-area" id="uploadArea">
        <div class="upload-icon">📤</div>
        <div class="upload-text">اسحب الملفات هنا أو انقر للاختيار</div>
        <div class="upload-hint">PNG, JPG, PDF - حد أقصى 10MB</div>
        <input type="file" id="fileInput" multiple accept="${options.accept || '.png,.jpg,.jpeg,.pdf,.txt'}" hidden />
      </div>
      <div class="upload-progress" id="uploadProgress" style="display:none;">
        <div class="progress-bar">
          <div class="progress-fill" id="progressFill"></div>
        </div>
        <div class="progress-text" id="progressText">جاري الرفع...</div>
      </div>
      <div class="upload-form" id="uploadForm" style="display:none;">
        <div class="form-group">
          <label>الفئة</label>
          <select class="file-category">
            <option value="general">عام</option>
            <option value="medical">سجل طبي</option>
            <option value="lab">نتائج مختبر</option>
            <option value="radiology">أشعة</option>
            <option value="prescription">وصفة طبية</option>
            <option value="id">وثائق شخصية</option>
          </select>
        </div>
        <div class="form-group">
          <label>الوصف</label>
          <textarea class="file-description" placeholder="أضف وصفاً للملف (اختياري)"></textarea>
        </div>
        <div class="form-group">
          <label>الوسوم (مفصولة بفاصلة)</label>
          <input type="text" class="file-tags" placeholder="مثال: طوارئ, أهم" />
        </div>
        <div class="upload-actions">
          <button class="btn primary confirm-upload">تأكيد الرفع</button>
          <button class="btn dark cancel-upload">إلغاء</button>
        </div>
      </div>
    `;
    
    const uploadArea = uploader.querySelector('#uploadArea');
    const fileInput = uploader.querySelector('#fileInput');
    const uploadProgress = uploader.querySelector('#uploadProgress');
    const uploadForm = uploader.querySelector('#uploadForm');
    const progressFill = uploader.querySelector('#progressFill');
    const progressText = uploader.querySelector('#progressText');
    
    let selectedFiles = [];
    
    uploadArea.onclick = () => fileInput.click();
    
    fileInput.onchange = (e) => {
      selectedFiles = Array.from(e.target.files);
      uploadForm.style.display = 'block';
      uploadArea.style.display = 'none';
    };
    
    uploadArea.ondragover = (e) => {
      e.preventDefault();
      uploadArea.classList.add('drag-over');
    };
    
    uploadArea.ondragleave = () => {
      uploadArea.classList.remove('drag-over');
    };
    
    uploadArea.ondrop = (e) => {
      e.preventDefault();
      uploadArea.classList.remove('drag-over');
      selectedFiles = Array.from(e.dataTransfer.files);
      uploadForm.style.display = 'block';
      uploadArea.style.display = 'none';
    };
    
    uploader.querySelector('.cancel-upload').onclick = () => {
      uploadForm.style.display = 'none';
      uploadArea.style.display = 'block';
      selectedFiles = [];
      fileInput.value = '';
    };
    
    uploader.querySelector('.confirm-upload').onclick = async () => {
      const category = uploader.querySelector('.file-category').value;
      const description = uploader.querySelector('.file-description').value;
      const tagsInput = uploader.querySelector('.file-tags').value;
      const tags = tagsInput ? tagsInput.split(',').map(t => t.trim()) : [];
      
      uploadForm.style.display = 'none';
      uploadProgress.style.display = 'block';
      
      const uploadedFiles = [];
      
      for (let i = 0; i < selectedFiles.length; i++) {
        const file = selectedFiles[i];
        const progress = ((i + 1) / selectedFiles.length) * 100;
        progressFill.style.width = progress + '%';
        progressText.textContent = `جاري رفع ${i + 1} من ${selectedFiles.length}...`;
        
        try {
          const uploaded = await uploadFile(file, {
            category,
            description,
            tags,
            ...options.metadata
          });
          uploadedFiles.push(uploaded);
        } catch (error) {
          console.error('Upload error:', error);
          alert(`فشل في رفع ${file.name}: ${error.message}`);
        }
      }
      
      uploadProgress.style.display = 'none';
      uploadArea.style.display = 'block';
      selectedFiles = [];
      fileInput.value = '';
      
      if (onUpload) {
        onUpload(uploadedFiles);
      }
    };
    
    container.appendChild(uploader);
  };
  
  const renderFileGallery = (container, files, onFileClick = null) => {
    container.innerHTML = '';
    
    if (!files || files.length === 0) {
      container.innerHTML = '<div class="no-files">لا توجد ملفات</div>';
      return;
    }
    
    const gallery = document.createElement('div');
    gallery.className = 'file-gallery';
    
    files.forEach(file => {
      const fileCard = document.createElement('div');
      fileCard.className = 'file-card';
      
      const icon = getFileIcon(file.type);
      const date = new Date(file.uploadedAt).toLocaleDateString('ar-IQ', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
      
      let preview = '';
      if (file.type.startsWith('image/')) {
        preview = `<img src="${file.data}" alt="${file.name}" class="file-preview" />`;
      } else {
        preview = `<div class="file-preview-icon">${icon}</div>`;
      }
      
      fileCard.innerHTML = `
        <div class="file-preview-container">
          ${preview}
        </div>
        <div class="file-info">
          <div class="file-name" title="${file.name}">${file.name}</div>
          <div class="file-meta">
            <span class="file-size">${formatFileSize(file.size)}</span>
            <span class="file-date">${date}</span>
          </div>
          ${file.description ? `<div class="file-description">${file.description}</div>` : ''}
          ${file.tags && file.tags.length ? `
            <div class="file-tags">
              ${file.tags.map(tag => `<span class="tag">${tag}</span>`).join('')}
            </div>
          ` : ''}
        </div>
        <div class="file-actions">
          <button class="file-btn download" title="تحميل">⬇️</button>
          <button class="file-btn delete" title="حذف">🗑️</button>
        </div>
      `;
      
      fileCard.onclick = (e) => {
        if (!e.target.closest('.file-actions')) {
          if (onFileClick) onFileClick(file);
        }
      };
      
      fileCard.querySelector('.download').onclick = () => {
        downloadFile(file);
      };
      
      fileCard.querySelector('.delete').onclick = () => {
        if (confirm('هل أنت متأكد من حذف هذا الملف؟')) {
          deleteFile(file.id);
          renderFileGallery(container, files.filter(f => f.id !== file.id), onFileClick);
        }
      };
      
      gallery.appendChild(fileCard);
    });
    
    container.appendChild(gallery);
  };
  
  const downloadFile = (file) => {
    const link = document.createElement('a');
    link.href = file.data;
    link.download = file.name;
    link.click();
  };
  
  const renderFileViewer = (container, file) => {
    container.innerHTML = '';
    
    const viewer = document.createElement('div');
    viewer.className = 'file-viewer';
    
    if (file.type.startsWith('image/')) {
      viewer.innerHTML = `
        <div class="viewer-header">
          <button class="close-viewer">✕</button>
          <div class="viewer-title">${file.name}</div>
          <button class="download-viewer">⬇️</button>
        </div>
        <div class="viewer-content">
          <img src="${file.data}" alt="${file.name}" />
        </div>
      `;
    } else if (file.type === 'application/pdf') {
      viewer.innerHTML = `
        <div class="viewer-header">
          <button class="close-viewer">✕</button>
          <div class="viewer-title">${file.name}</div>
          <button class="download-viewer">⬇️</button>
        </div>
        <div class="viewer-content">
          <div class="pdf-placeholder">
            <div class="pdf-icon">📄</div>
            <div>ملف PDF</div>
            <button class="btn primary" onclick="window.FileManagement.downloadFile(window.currentFile)">
              تحميل الملف
            </button>
          </div>
        </div>
      `;
    } else {
      viewer.innerHTML = `
        <div class="viewer-header">
          <button class="close-viewer">✕</button>
          <div class="viewer-title">${file.name}</div>
          <button class="download-viewer">⬇️</button>
        </div>
        <div class="viewer-content">
          <div class="text-content">${file.data}</div>
        </div>
      `;
    }
    
    window.currentFile = file;
    
    viewer.querySelector('.close-viewer').onclick = () => {
      container.innerHTML = '';
    };
    
    viewer.querySelector('.download-viewer').onclick = () => {
      downloadFile(file);
    };
    
    container.appendChild(viewer);
  };
  
  return {
    upload: uploadFile,
    getFilesByPatient,
    getFilesByCategory,
    getFilesByTag,
    getFileById,
    update: updateFile,
    delete: deleteFile,
    search: searchFiles,
    renderUploader: renderFileUploader,
    renderGallery: renderFileGallery,
    renderViewer: renderFileViewer,
    download: downloadFile
  };
})();
