// Digital Library Page Controller
const DigitalLibraryPage = {
  resources: [],

  init() {
    this.loadResources();
    this.bindEvents();
  },

  loadResources() {
    // Load resources from API
    this.resources = [
      {
        id: 1,
        title: 'الرياضيات للصف العاشر',
        author: 'وزارة التربية',
        type: 'pdf',
        category: 'textbooks',
        year: 2024,
        pages: 320,
        rating: 5,
        ratingCount: 245,
        badge: 'new'
      },
      {
        id: 2,
        title: 'الفيزياء الحديثة',
        author: 'د. أحمد كريم',
        type: 'pdf',
        category: 'reference',
        year: 2023,
        pages: 450,
        rating: 4,
        ratingCount: 512,
        badge: 'popular'
      },
      {
        id: 3,
        title: 'قصص للأطفال',
        author: 'سارة محمد',
        type: 'epub',
        category: 'fiction',
        year: 2024,
        pages: 180,
        rating: 4,
        ratingCount: 128
      },
      {
        id: 4,
        title: 'مقدمة في البرمجة',
        author: 'معهد التكنولوجيا',
        type: 'video',
        category: 'videos',
        year: 2024,
        duration: '12 ساعة',
        rating: 5,
        ratingCount: 89
      }
    ];
  },

  bindEvents() {
    // Upload button
    const btnUpload = document.getElementById('btn-upload');
    if (btnUpload) {
      btnUpload.addEventListener('click', () => this.showUploadModal());
    }

    // Add resource button
    const btnAdd = document.getElementById('btn-add-resource');
    if (btnAdd) {
      btnAdd.addEventListener('click', () => this.showAddResourceModal());
    }

    // Search
    const searchInput = document.getElementById('library-search');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => this.searchResources(e.target.value));
    }

    // Filters
    const categoryFilter = document.getElementById('library-category');
    const gradeFilter = document.getElementById('library-grade');
    const typeFilter = document.getElementById('library-type');

    [categoryFilter, gradeFilter, typeFilter].forEach(filter => {
      if (filter) {
        filter.addEventListener('change', () => this.filterResources());
      }
    });

    // Book cards
    document.querySelectorAll('.book-card').forEach(card => {
      const readBtn = card.querySelector('.btn--primary');
      const downloadBtn = card.querySelector('.btn--secondary');

      if (readBtn) {
        readBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.openBook(card);
        });
      }

      if (downloadBtn) {
        downloadBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.downloadResource(card);
        });
      }
    });

    // Category cards
    document.querySelectorAll('.category-card').forEach(card => {
      card.addEventListener('click', () => {
        const category = card.querySelector('.category-card__title').textContent;
        this.filterByCategory(category);
      });
    });
  },

  showUploadModal() {
    Modal.show({
      title: 'رفع كتاب جديد',
      size: 'large',
      content: `
        <div class="upload-form">
          <div class="upload-area" id="upload-dropzone">
            <div class="upload-area__icon">
              <svg class="icon-xl" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <div class="upload-area__text">اسحب الملف هنا أو انقر للاختيار</div>
            <div class="upload-area__hint">PDF, EPUB (حتى 50MB)</div>
            <input type="file" id="file-input" accept=".pdf,.epub" hidden />
          </div>
          <div class="upload-progress" id="upload-progress" hidden>
            <div class="upload-progress__bar">
              <div class="upload-progress__fill" style="width: 0%"></div>
            </div>
            <div class="upload-progress__text">
              <span>جاري الرفع...</span>
              <span id="upload-percent">0%</span>
            </div>
          </div>
          <form class="form-group" id="book-details-form" hidden>
            <div class="form-group">
              <label class="form-label form-label--required">عنوان الكتاب</label>
              <input type="text" class="form-input" name="title" required />
            </div>
            <div class="form-group">
              <label class="form-label form-label--required">المؤلف</label>
              <input type="text" class="form-input" name="author" required />
            </div>
            <div class="form-row">
              <div class="form-group">
                <label class="form-label">الفئة</label>
                <select class="form-select" name="category">
                  <option value="textbooks">كتب مدرسية</option>
                  <option value="reference">مراجع علمية</option>
                  <option value="fiction">روايات وقصص</option>
                </select>
              </div>
              <div class="form-group">
                <label class="form-label">المرحلة</label>
                <select class="form-select" name="grade">
                  <option value="primary">الابتدائية</option>
                  <option value="middle">المتوسطة</option>
                  <option value="high">الثانوية</option>
                </select>
              </div>
            </div>
            <div class="form-group">
              <label class="form-label">الوصف</label>
              <textarea class="form-input" name="description" rows="3"></textarea>
            </div>
          </form>
        </div>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'رفع', variant: 'primary', onClick: () => this.uploadBook() }
      ]
    });

    // Setup drag and drop
    const dropzone = document.getElementById('upload-dropzone');
    const fileInput = document.getElementById('file-input');

    if (dropzone && fileInput) {
      dropzone.addEventListener('click', () => fileInput.click());
      fileInput.addEventListener('change', () => this.handleFileSelect(fileInput.files[0]));

      dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--color-primary)';
      });

      dropzone.addEventListener('dragleave', () => {
        dropzone.style.borderColor = 'var(--color-border)';
      });

      dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--color-border)';
        const file = e.dataTransfer.files[0];
        this.handleFileSelect(file);
      });
    }
  },

  handleFileSelect(file) {
    if (!file) return;

    const progress = document.getElementById('upload-progress');
    const progressFill = progress.querySelector('.upload-progress__fill');
    const progressPercent = document.getElementById('upload-percent');
    const detailsForm = document.getElementById('book-details-form');

    progress.hidden = false;
    detailsForm.hidden = false;

    // Simulate upload progress
    let percent = 0;
    const interval = setInterval(() => {
      percent += 10;
      progressFill.style.width = percent + '%';
      progressPercent.textContent = percent + '%';

      if (percent >= 100) {
        clearInterval(interval);
        Toast.show('تم رفع الملف بنجاح', 'success');
      }
    }, 200);
  },

  uploadBook() {
    const form = document.getElementById('book-details-form');
    if (!form) return;

    // Get form data and upload
    Modal.close();
    Toast.show('تم إضافة الكتاب بنجاح', 'success');
  },

  showAddResourceModal() {
    Modal.show({
      title: 'إضافة مورد جديد',
      size: 'large',
      content: `
        <form class="resource-form" id="resource-form">
          <div class="form-group">
            <label class="form-label form-label--required">نوع المورد</label>
            <select class="form-select" name="type" required>
              <option value="video">فيديو</option>
              <option value="audio">صوت</option>
              <option value="article">مقال</option>
              <option value="link">رابط خارجي</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">العنوان</label>
            <input type="text" class="form-input" name="title" required />
          </div>
          <div class="form-group">
            <label class="form-label">الرابط</label>
            <input type="url" class="form-input" name="url" placeholder="https://" />
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea class="form-input" name="description" rows="3"></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">الفئة</label>
              <select class="form-select" name="category">
                <option value="videos">فيديوهات تعليمية</option>
                <option value="audio">مواد صوتية</option>
                <option value="articles">مقالات وأبحاث</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">المرحلة</label>
              <select class="form-select" name="grade">
                <option value="all">الجميع</option>
                <option value="primary">الابتدائية</option>
                <option value="middle">المتوسطة</option>
                <option value="high">الثانوية</option>
              </select>
            </div>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addResource() }
      ]
    });
  },

  addResource() {
    const form = document.getElementById('resource-form');
    if (!form) return;

    Modal.close();
    Toast.show('تم إضافة المورد بنجاح', 'success');
  },

  searchResources(query) {
    query = query.toLowerCase();
    document.querySelectorAll('.book-card').forEach(card => {
      const title = card.querySelector('.book-card__title').textContent.toLowerCase();
      const author = card.querySelector('.book-card__author').textContent.toLowerCase();
      const visible = title.includes(query) || author.includes(query);
      card.style.display = visible ? 'flex' : 'none';
    });
  },

  filterResources() {
    const category = document.getElementById('library-category')?.value || 'all';
    const grade = document.getElementById('library-grade')?.value || 'all';
    const type = document.getElementById('library-type')?.value || 'all';

    // Apply filters (in real app, this would filter from data)
    console.log('Filtering:', { category, grade, type });
  },

  filterByCategory(category) {
    // Filter by category
    console.log('Filtering by category:', category);
  },

  openBook(card) {
    const title = card.querySelector('.book-card__title').textContent;
    const author = card.querySelector('.book-card__author').textContent;

    Modal.show({
      title: title,
      size: 'fullscreen',
      content: `
        <div class="book-reader">
          <div class="book-reader__main">
            <div class="book-reader__content">
              <h1>${title}</h1>
              <p>بواسطة: ${author}</p>
              <hr />
              <p>محتوى الكتاب...</p>
              <p>هنا يظهر محتوى الكتاب بشكل تفاعلي مع إمكانية التنقل بين الصفحات.</p>
            </div>
            <div class="book-reader__controls">
              <button class="btn btn--ghost btn--icon">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>
              </button>
              <span>صفحة 1 من 320</span>
              <button class="btn btn--ghost btn--icon">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
              </button>
            </div>
          </div>
          <div class="book-reader__sidebar">
            <div class="book-reader__toc">
              <div class="toc-item toc-item--active">الفصل الأول</div>
              <div class="toc-item">الفصل الثاني</div>
              <div class="toc-item">الفصل الثالث</div>
              <div class="toc-item">الفصل الرابع</div>
              <div class="toc-item">الفصل الخامس</div>
            </div>
          </div>
        </div>
      `,
      actions: []
    });
  },

  downloadResource(card) {
    const title = card.querySelector('.book-card__title').textContent;
    Toast.show(`جاري تحميل ${title}...`, 'info');
    
    // Simulate download
    setTimeout(() => {
      Toast.show('تم التحميل بنجاح', 'success');
    }, 2000);
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => DigitalLibraryPage.init());
} else {
  DigitalLibraryPage.init();
}
