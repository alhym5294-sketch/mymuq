// Document Management System

// Sample Data
let documents = [
    {
        id: 1,
        name: "تقرير درجات الفصل الأول 2024",
        category: "أكاديمي",
        type: "PDF",
        folderId: null,
        description: "تقرير شامل لدرجات جميع الطلاب",
        tags: ["درجات", "2024", "فصل أول"],
        size: 2.5,
        uploadDate: "2024-10-15",
        shareWith: "المعلمين",
        shared: true,
        starred: false,
        deleted: false
    },
    {
        id: 2,
        name: "قوائم الرواتب أكتوبر 2024",
        category: "مالي",
        type: "Excel",
        folderId: 1,
        description: "قوائم الرواتب الشهرية",
        tags: ["رواتب", "2024", "أكتوبر"],
        size: 1.8,
        uploadDate: "2024-10-10",
        shareWith: "خاص",
        shared: false,
        starred: true,
        deleted: false
    },
    {
        id: 3,
        name: "اللائحة الداخلية للمدرسة",
        category: "قانوني",
        type: "PDF",
        folderId: null,
        description: "القواعد واللوائح المدرسية",
        tags: ["لوائح", "قواعد"],
        size: 3.2,
        uploadDate: "2024-09-01",
        shareWith: "الكل",
        shared: true,
        starred: true,
        deleted: false
    },
    {
        id: 4,
        name: "محضر اجتماع مجلس الإدارة",
        category: "إداري",
        type: "Word",
        folderId: 2,
        description: "محضر اجتماع شهر أكتوبر",
        tags: ["اجتماع", "مجلس الإدارة"],
        size: 0.5,
        uploadDate: "2024-10-20",
        shareWith: "الإدارة",
        shared: true,
        starred: false,
        deleted: false
    },
    {
        id: 5,
        name: "سجل التطعيمات",
        category: "طبي",
        type: "Excel",
        folderId: 3,
        description: "سجل تطعيمات الطلاب",
        tags: ["تطعيمات", "صحة"],
        size: 1.2,
        uploadDate: "2024-10-18",
        shareWith: "المعلمين",
        shared: true,
        starred: false,
        deleted: false
    }
];

let folders = [
    {
        id: 1,
        name: "المالية",
        parentId: null,
        color: "#27ae60",
        description: "المستندات المالية",
        documentCount: 5
    },
    {
        id: 2,
        name: "الإدارة",
        parentId: null,
        color: "#3498db",
        description: "المستندات الإدارية",
        documentCount: 8
    },
    {
        id: 3,
        name: "الصحة",
        parentId: null,
        color: "#e74c3c",
        description: "السجلات الطبية",
        documentCount: 3
    },
    {
        id: 4,
        name: "الأكاديمية",
        parentId: null,
        color: "#9b59b6",
        description: "المستندات الأكاديمية",
        documentCount: 12
    }
];

let currentFolderId = null;
let documentIdCounter = 6;
let folderIdCounter = 5;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadFolders();
    loadDocuments();
    loadFolderSelects();
    setupFileUpload();
});

// Load Stats
function loadStats() {
    const totalDocs = documents.filter(d => !d.deleted).length;
    const totalFolders = folders.length;
    const totalStorage = documents.filter(d => !d.deleted).reduce((sum, d) => sum + d.size, 0);
    const sharedDocs = documents.filter(d => !d.deleted && d.shared).length;
    
    document.getElementById('totalDocuments').textContent = totalDocs;
    document.getElementById('totalFolders').textContent = totalFolders;
    document.getElementById('totalStorage').textContent = totalStorage.toFixed(1) + ' MB';
    document.getElementById('sharedDocuments').textContent = sharedDocs;
}

// Load Folders
function loadFolders() {
    const grid = document.getElementById('foldersGrid');
    grid.innerHTML = '';
    
    const parentFolders = folders.filter(f => f.parentId === currentFolderId);
    
    if (parentFolders.length === 0) {
        document.getElementById('foldersSection').style.display = 'none';
        return;
    }
    
    document.getElementById('foldersSection').style.display = 'block';
    
    parentFolders.forEach(folder => {
        const card = document.createElement('div');
        card.className = 'folder-card';
        card.onclick = () => goToFolder(folder.id);
        
        card.innerHTML = `
            <div class="folder-icon" style="color: ${Utils.escapeHtml(folder.color)}">
                <i class="fas fa-folder"></i>
            </div>
            <div class="folder-name">${Utils.escapeHtml(folder.name)}</div>
            <div class="folder-info">${Utils.escapeHtml(folder.documentCount)} مستند</div>
            <div class="folder-actions">
                <button class="btn-edit" onclick="event.stopPropagation(); editFolder(${Utils.jsArg(folder.id)})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn-delete" onclick="event.stopPropagation(); deleteFolder(${Utils.jsArg(folder.id)})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;
        
        grid.appendChild(card);
    });
}

// Load Documents
function loadDocuments() {
    const grid = document.getElementById('documentsGrid');
    grid.innerHTML = '';
    
    const filteredDocuments = filterDocumentsData();
    
    if (filteredDocuments.length === 0) {
        document.getElementById('documentsSection').style.display = 'none';
        return;
    }
    
    document.getElementById('documentsSection').style.display = 'block';
    
    filteredDocuments.forEach(doc => {
        const card = document.createElement('div');
        card.className = 'document-card';
        card.onclick = () => showDocumentDetails(doc.id);
        
        const fileIcon = getFileIcon(doc.type);
        
        card.innerHTML = `
            <div class="document-icon ${Utils.escapeHtml(doc.type)}">
                <i class="fas ${Utils.escapeHtml(fileIcon)}"></i>
            </div>
            <div class="document-name">${Utils.escapeHtml(doc.name)}</div>
            <div class="document-info">${Utils.escapeHtml(doc.category)} • ${Utils.escapeHtml(doc.size)} MB</div>
            <div class="document-meta">
                <span>${Utils.escapeHtml(formatDate(doc.uploadDate))}</span>
                ${doc.starred ? '<i class="fas fa-star" style="color: #f39c12;"></i>' : ''}
            </div>
            <div class="document-actions">
                <button class="btn-download" onclick="event.stopPropagation(); downloadDocument(${Utils.jsArg(doc.id)})">
                    <i class="fas fa-download"></i>
                </button>
                <button class="btn-share" onclick="event.stopPropagation(); openShareModal(${Utils.jsArg(doc.id)})">
                    <i class="fas fa-share"></i>
                </button>
                <button class="btn-star" onclick="event.stopPropagation(); toggleStar(${Utils.jsArg(doc.id)})">
                    <i class="fas fa-${doc.starred ? 'star' : 'star'}"></i>
                </button>
                <button class="btn-delete" onclick="event.stopPropagation(); deleteDocument(${Utils.jsArg(doc.id)})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;
        
        grid.appendChild(card);
    });
}

// Load Recent Documents
function loadRecentDocuments() {
    const container = document.getElementById('recentDocuments');
    container.innerHTML = '';
    
    const recentDocs = documents
        .filter(d => !d.deleted)
        .sort((a, b) => new Date(b.uploadDate) - new Date(a.uploadDate))
        .slice(0, 10);
    
    renderDocumentList(container, recentDocs);
}

// Load Shared Documents
function loadSharedDocuments() {
    const container = document.getElementById('sharedDocuments');
    container.innerHTML = '';
    
    const sharedDocs = documents.filter(d => !d.deleted && d.shared);
    
    renderDocumentList(container, sharedDocs);
}

// Load Starred Documents
function loadStarredDocuments() {
    const container = document.getElementById('starredDocuments');
    container.innerHTML = '';
    
    const starredDocs = documents.filter(d => !d.deleted && d.starred);
    
    renderDocumentList(container, starredDocs);
}

// Load Trash Documents
function loadTrashDocuments() {
    const container = document.getElementById('trashDocuments');
    container.innerHTML = '';
    
    const trashDocs = documents.filter(d => d.deleted);
    
    renderDocumentList(container, trashDocs);
}

// Render Document List
function renderDocumentList(container, docs) {
    if (docs.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #7f8c8d; padding: 40px;">لا توجد مستندات</p>';
        return;
    }
    
    docs.forEach(doc => {
        const item = document.createElement('div');
        item.className = 'document-list-item';
        
        const fileIcon = getFileIcon(doc.type);
        
        item.innerHTML = `
            <div class="document-icon ${Utils.escapeHtml(doc.type)}">
                <i class="fas ${Utils.escapeHtml(fileIcon)}"></i>
            </div>
            <div class="document-details">
                <div class="document-name">${Utils.escapeHtml(doc.name)}</div>
                <div class="document-meta">
                    ${Utils.escapeHtml(doc.category)} • ${Utils.escapeHtml(doc.size)} MB • ${Utils.escapeHtml(formatDate(doc.uploadDate))}
                </div>
            </div>
            <div class="document-actions">
                ${doc.deleted ? `
                    <button class="btn-download" onclick="restoreDocument(${Utils.jsArg(doc.id)})">
                        <i class="fas fa-undo"></i> استعادة
                    </button>
                    <button class="btn-delete" onclick="permanentDelete(${Utils.jsArg(doc.id)})">
                        <i class="fas fa-trash"></i> حذف نهائي
                    </button>
                ` : `
                    <button class="btn-download" onclick="downloadDocument(${Utils.jsArg(doc.id)})">
                        <i class="fas fa-download"></i>
                    </button>
                    <button class="btn-share" onclick="openShareModal(${Utils.jsArg(doc.id)})">
                        <i class="fas fa-share"></i>
                    </button>
                    <button class="btn-delete" onclick="deleteDocument(${Utils.jsArg(doc.id)})">
                        <i class="fas fa-trash"></i>
                    </button>
                `}
            </div>
        `;
        
        container.appendChild(item);
    });
}

// Filter Documents
function filterDocumentsData() {
    const category = document.getElementById('categoryFilter').value;
    const type = document.getElementById('typeFilter').value;
    const folder = document.getElementById('folderFilter').value;
    const search = document.getElementById('searchInput').value.toLowerCase();
    
    return documents.filter(doc => {
        if (doc.deleted) return false;
        if (currentFolderId !== null && doc.folderId !== currentFolderId) return false;
        if (category && doc.category !== category) return false;
        if (type && doc.type !== type) return false;
        if (folder && doc.folderId !== parseInt(folder)) return false;
        if (search && !doc.name.toLowerCase().includes(search)) return false;
        return true;
    });
}

function filterDocuments() {
    loadDocuments();
}

// Switch Tabs
function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.closest('.tab-btn').classList.add('active');
    document.getElementById(tabName + 'Tab').classList.add('active');
    
    if (tabName === 'recent') loadRecentDocuments();
    else if (tabName === 'shared') loadSharedDocuments();
    else if (tabName === 'starred') loadStarredDocuments();
    else if (tabName === 'trash') loadTrashDocuments();
}

// Folder Navigation
function goToFolder(folderId) {
    currentFolderId = folderId;
    updateBreadcrumb();
    loadFolders();
    loadDocuments();
}

function updateBreadcrumb() {
    const breadcrumb = document.getElementById('breadcrumb');
    breadcrumb.innerHTML = `
        <span class="breadcrumb-item" onclick="goToFolder(null)">
            <i class="fas fa-home"></i> الرئيسية
        </span>
    `;
    
    if (currentFolderId !== null) {
        const folder = folders.find(f => f.id === currentFolderId);
        if (folder) {
            breadcrumb.innerHTML += `
                <span class="breadcrumb-item">${Utils.escapeHtml(folder.name)}</span>
            `;
        }
    }
}

// Modal Functions
function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

// Setup File Upload
function setupFileUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    uploadArea.onclick = () => fileInput.click();
    
    uploadArea.ondragover = (e) => {
        e.preventDefault();
        uploadArea.style.background = '#f8f9fa';
    };
    
    uploadArea.ondragleave = () => {
        uploadArea.style.background = 'transparent';
    };
    
    uploadArea.ondrop = (e) => {
        e.preventDefault();
        uploadArea.style.background = 'transparent';
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            fileInput.files = files;
        }
    };
}

// Upload Document
function handleUpload(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    const fileInput = document.getElementById('fileInput');
    
    if (fileInput.files.length === 0) {
        showToast('يرجى اختيار ملف', 'error');
        return;
    }
    
    const file = fileInput.files[0];
    const fileType = getFileType(file.name);
    
    const newDocument = {
        id: documentIdCounter++,
        name: formData.get('name'),
        category: formData.get('category'),
        type: fileType,
        folderId: formData.get('folderId') ? parseInt(formData.get('folderId')) : null,
        description: formData.get('description'),
        tags: formData.get('tags') ? formData.get('tags').split(',').map(t => t.trim()) : [],
        size: (file.size / (1024 * 1024)).toFixed(1),
        uploadDate: new Date().toISOString().split('T')[0],
        shareWith: formData.get('shareWith'),
        shared: formData.get('shareWith') !== 'خاص',
        starred: false,
        deleted: false
    };
    
    documents.push(newDocument);
    
    // Update folder document count
    if (newDocument.folderId) {
        const folder = folders.find(f => f.id === newDocument.folderId);
        if (folder) folder.documentCount++;
    }
    
    loadStats();
    loadDocuments();
    loadFolderSelects();
    closeModal('uploadModal');
    form.reset();
    showToast('تم رفع المستند بنجاح', 'success');
}

// Create Folder
function handleCreateFolder(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const newFolder = {
        id: folderIdCounter++,
        name: formData.get('name'),
        parentId: formData.get('parentId') ? parseInt(formData.get('parentId')) : null,
        color: formData.get('color'),
        description: formData.get('description'),
        documentCount: 0
    };
    
    folders.push(newFolder);
    
    loadStats();
    loadFolders();
    loadFolderSelects();
    closeModal('createFolderModal');
    form.reset();
    showToast('تم إنشاء المجلد بنجاح', 'success');
}

// Share Document
function openShareModal(documentId) {
    document.getElementById('shareDocumentId').value = documentId;
    openModal('shareModal');
}

function handleShare(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const documentId = parseInt(formData.get('documentId'));
    const doc = documents.find(d => d.id === documentId);
    
    if (doc) {
        doc.shareWith = formData.get('shareWith');
        doc.shared = true;
    }
    
    loadStats();
    loadDocuments();
    closeModal('shareModal');
    form.reset();
    showToast('تم مشاركة المستند بنجاح', 'success');
}

// Delete Functions
function deleteDocument(id) {
    if (confirm('هل أنت متأكد من حذف هذا المستند؟')) {
        const doc = documents.find(d => d.id === id);
        if (doc) {
            doc.deleted = true;
            
            // Update folder document count
            if (doc.folderId) {
                const folder = folders.find(f => f.id === doc.folderId);
                if (folder) folder.documentCount--;
            }
        }
        
        loadStats();
        loadDocuments();
        loadFolders();
        showToast('تم حذف المستند', 'success');
    }
}

function restoreDocument(id) {
    const doc = documents.find(d => d.id === id);
    if (doc) {
        doc.deleted = false;
        
        // Update folder document count
        if (doc.folderId) {
            const folder = folders.find(f => f.id === doc.folderId);
            if (folder) folder.documentCount++;
        }
    }
    
    loadStats();
    loadTrashDocuments();
    loadDocuments();
    loadFolders();
    showToast('تم استعادة المستند', 'success');
}

function permanentDelete(id) {
    if (confirm('هل أنت متأكد من الحذف النهائي؟ لا يمكن التراجع عن هذا الإجراء.')) {
        documents = documents.filter(d => d.id !== id);
        loadStats();
        loadTrashDocuments();
        showToast('تم الحذف النهائي', 'success');
    }
}

function deleteFolder(id) {
    if (confirm('هل أنت متأكد من حذف هذا المجلد؟ سيتم حذف جميع المستندات بداخله.')) {
        const folder = folders.find(f => f.id === id);
        if (folder) {
            // Delete documents in folder
            documents.forEach(doc => {
                if (doc.folderId === id) {
                    doc.deleted = true;
                }
            });
            
            // Delete folder
            folders = folders.filter(f => f.id !== id);
        }
        
        loadStats();
        loadFolders();
        loadDocuments();
        loadFolderSelects();
        showToast('تم حذف المجلد', 'success');
    }
}

// Toggle Star
function toggleStar(id) {
    const doc = documents.find(d => d.id === id);
    if (doc) {
        doc.starred = !doc.starred;
        loadDocuments();
    }
}

// Download Document
function downloadDocument(id) {
    const doc = documents.find(d => d.id === id);
    if (doc) {
        showToast('جاري تنزيل ' + doc.name, 'success');
        // In real implementation, this would trigger actual download
    }
}

// Show Document Details
function showDocumentDetails(id) {
    const doc = documents.find(d => d.id === id);
    if (!doc) return;
    
    const content = document.getElementById('documentDetailsContent');
    content.innerHTML = `
        <div class="document-details">
            <h3>${Utils.escapeHtml(doc.name)}</h3>
            <div class="detail-row">
                <span class="label">التصنيف:</span>
                <span class="value">${Utils.escapeHtml(doc.category)}</span>
            </div>
            <div class="detail-row">
                <span class="label">نوع الملف:</span>
                <span class="value">${Utils.escapeHtml(doc.type)}</span>
            </div>
            <div class="detail-row">
                <span class="label">الحجم:</span>
                <span class="value">${Utils.escapeHtml(doc.size)} MB</span>
            </div>
            <div class="detail-row">
                <span class="label">تاريخ الرفع:</span>
                <span class="value">${Utils.escapeHtml(formatDate(doc.uploadDate))}</span>
            </div>
            <div class="detail-row">
                <span class="label">الوصف:</span>
                <span class="value">${Utils.escapeHtml(doc.description || 'لا يوجد')}</span>
            </div>
            <div class="detail-row">
                <span class="label">الوسوم:</span>
                <span class="value">${Utils.escapeHtml(doc.tags.join(', ') || 'لا يوجد')}</span>
            </div>
            <div class="detail-row">
                <span class="label">مشاركة مع:</span>
                <span class="value">${Utils.escapeHtml(doc.shareWith)}</span>
            </div>
            <div class="detail-row">
                <span class="label">الحالة:</span>
                <span class="value">${doc.starred ? '⭐ مميز' : 'عادي'}</span>
            </div>
        </div>
    `;
    
    openModal('documentDetailsModal');
}

// Load Folder Selects
function loadFolderSelects() {
    const uploadFolderSelect = document.getElementById('uploadFolderSelect');
    const parentFolderSelect = document.getElementById('parentFolderSelect');
    const folderFilter = document.getElementById('folderFilter');
    
    uploadFolderSelect.innerHTML = '<option value="">بدون مجلد</option>';
    parentFolderSelect.innerHTML = '<option value="">بدون مجلد أب</option>';
    folderFilter.innerHTML = '<option value="">الكل</option>';
    
    folders.forEach(folder => {
        uploadFolderSelect.innerHTML += `<option value="${Utils.escapeHtml(folder.id)}">${Utils.escapeHtml(folder.name)}</option>`;
        parentFolderSelect.innerHTML += `<option value="${Utils.escapeHtml(folder.id)}">${Utils.escapeHtml(folder.name)}</option>`;
        folderFilter.innerHTML += `<option value="${Utils.escapeHtml(folder.id)}">${Utils.escapeHtml(folder.name)}</option>`;
    });
}

// Helper Functions
function getFileType(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const types = {
        'pdf': 'PDF',
        'doc': 'Word',
        'docx': 'Word',
        'xls': 'Excel',
        'xlsx': 'Excel',
        'ppt': 'PowerPoint',
        'pptx': 'PowerPoint',
        'jpg': 'صورة',
        'jpeg': 'صورة',
        'png': 'صورة',
        'gif': 'صورة',
        'mp4': 'فيديو',
        'avi': 'فيديو',
        'mov': 'فيديو'
    };
    return types[ext] || 'أخرى';
}

function getFileIcon(type) {
    const icons = {
        'PDF': 'fa-file-pdf',
        'Word': 'fa-file-word',
        'Excel': 'fa-file-excel',
        'PowerPoint': 'fa-file-powerpoint',
        'صورة': 'fa-file-image',
        'فيديو': 'fa-file-video',
        'أخرى': 'fa-file'
    };
    return icons[type] || 'fa-file';
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('ar-SA');
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast show ${type}`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Edit Functions (placeholder)
function editFolder(id) {
    showToast('سيتم إضافة وظيفة التعديل قريباً', 'success');
}
