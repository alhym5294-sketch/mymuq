// Security Surveillance Page Controller
const SecuritySurveillancePage = {
  cameras: [],
  accessLogs: [],

  init() {
    this.loadCameras();
    this.loadAccessLogs();
    this.bindEvents();
    this.startMonitoring();
  },

  loadCameras() {
    // Load cameras from API
    this.cameras = [
      { id: 1, name: 'كاميرا 1', location: 'البوابة الرئيسية', status: 'live' },
      { id: 2, name: 'كاميرا 2', location: 'الممر الرئيسي', status: 'live' },
      { id: 3, name: 'كاميرا 3', location: 'ساحة المدرسة', status: 'live' },
      { id: 4, name: 'كاميرا 4', location: 'المصفى', status: 'offline' }
    ];
  },

  loadAccessLogs() {
    // Load access logs from API
    this.accessLogs = [
      { person: 'أحمد محمد', type: 'طالب', time: '8:15 ص', gate: 'البوابة الرئيسية', status: 'entry' },
      { person: 'محمد علي', type: 'معلم', time: '7:45 ص', gate: 'بوابة الموظفين', status: 'entry' },
      { person: 'سارة أحمد', type: 'زائر', time: '9:30 ص', gate: 'البوابة الرئيسية', status: 'exit' }
    ];
  },

  bindEvents() {
    // Add camera button
    const btnAddCamera = document.getElementById('btn-add-camera');
    if (btnAddCamera) {
      btnAddCamera.addEventListener('click', () => this.showAddCameraModal());
    }

    // Add user button
    const btnAddUser = document.getElementById('btn-add-user');
    if (btnAddUser) {
      btnAddUser.addEventListener('click', () => this.showAddUserModal());
    }

    // Camera actions
    document.querySelectorAll('.camera-feed').forEach(feed => {
      const zoomBtn = feed.querySelector('[aria-label="تكبير"]');
      const recordBtn = feed.querySelector('[aria-label="تسجيل"]');

      if (zoomBtn) {
        zoomBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.zoomCamera(feed);
        });
      }

      if (recordBtn) {
        recordBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.recordCamera(feed);
        });
      }
    });
  },

  startMonitoring() {
    // Monitor cameras every 10 seconds
    setInterval(() => {
      this.checkCameraStatus();
    }, 10000);
  },

  checkCameraStatus() {
    // Check camera status and update
    console.log('Checking camera status...');
  },

  showAddCameraModal() {
    Modal.show({
      title: 'إضافة كاميرا جديدة',
      size: 'large',
      content: `
        <form class="camera-form" id="camera-form">
          <div class="form-group">
            <label class="form-label form-label--required">اسم الكاميرا</label>
            <input type="text" class="form-input" name="name" placeholder="مثال: كاميرا 5" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الموقع</label>
            <input type="text" class="form-input" name="location" placeholder="مثال: البوابة الخلفية" required />
          </div>
          <div class="form-group">
            <label class="form-label">عنوان IP</label>
            <input type="text" class="form-input" name="ip" placeholder="192.168.1.xxx" />
          </div>
          <div class="form-group">
            <label class="form-label">المنفذ</label>
            <input type="number" class="form-input" name="port" value="8080" />
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="recording" checked />
              <span class="form-check__label">تفعيل التسجيل التلقائي</span>
            </label>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="motion" checked />
              <span class="form-check__label">كشف الحركة</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addCamera() }
      ]
    });
  },

  addCamera() {
    const form = document.getElementById('camera-form');
    if (!form) return;

    const formData = new FormData(form);
    const cameraData = {
      name: formData.get('name'),
      location: formData.get('location'),
      ip: formData.get('ip'),
      port: formData.get('port'),
      recording: formData.get('recording') === 'on',
      motion: formData.get('motion') === 'on'
    };

    console.log('Adding camera:', cameraData);

    Modal.close();
    Toast.show('تم إضافة الكاميرا بنجاح', 'success');
  },

  showAddUserModal() {
    Modal.show({
      title: 'إضافة مستخدم جديد',
      size: 'large',
      content: `
        <form class="user-form" id="user-form">
          <div class="form-group">
            <label class="form-label form-label--required">الاسم الكامل</label>
            <input type="text" class="form-input" name="name" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">نوع المستخدم</label>
            <select class="form-select" name="type" required>
              <option value="student">طالب</option>
              <option value="teacher">معلم</option>
              <option value="staff">موظف</option>
              <option value="visitor">زائر</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">رقم الهوية</label>
            <input type="text" class="form-input" name="idNumber" />
          </div>
          <div class="form-group">
            <label class="form-label">البطاقة الذكية</label>
            <input type="text" class="form-input" name="cardId" placeholder="رقم البطاقة" />
          </div>
          <div class="form-group">
            <label class="form-label">صلاحيات الدخول</label>
            <select class="form-select" name="access">
              <option value="all">جميع البوابات</option>
              <option value="main">البوابة الرئيسية فقط</option>
              <option value="staff">بوابة الموظفين فقط</option>
              <option value="restricted">محدود</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="active" checked />
              <span class="form-check__label">تفعيل الحساب فوراً</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addUser() }
      ]
    });
  },

  addUser() {
    const form = document.getElementById('user-form');
    if (!form) return;

    const formData = new FormData(form);
    const userData = {
      name: formData.get('name'),
      type: formData.get('type'),
      idNumber: formData.get('idNumber'),
      cardId: formData.get('cardId'),
      access: formData.get('access'),
      active: formData.get('active') === 'on'
    };

    console.log('Adding user:', userData);

    Modal.close();
    Toast.show('تم إضافة المستخدم بنجاح', 'success');
  },

  zoomCamera(feed) {
    const cameraName = feed.querySelector('.camera-feed__name').textContent;
    const location = feed.querySelector('.camera-feed__location').textContent;

    Modal.show({
      title: `تكبير - ${cameraName}`,
      size: 'large',
      content: `
        <div class="camera-zoom-view">
          <div class="camera-zoom-view__video">
            <div class="map-placeholder">
              <svg class="icon-xl" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
              <p>عرض تفصيلي للكاميرا</p>
              <p>${location}</p>
            </div>
          </div>
          <div class="camera-zoom-view__controls">
            <button class="btn btn--secondary">تصوير لقطة</button>
            <button class="btn btn--secondary">بدء التسجيل</button>
            <button class="btn btn--danger">إيقاف</button>
          </div>
        </div>
      `,
      actions: [
        { text: 'إغلاق', variant: 'secondary' }
      ]
    });
  },

  recordCamera(feed) {
    const cameraName = feed.querySelector('.camera-feed__name').textContent;
    Toast.show(`جاري بدء تسجيل ${cameraName}...`, 'info');
    
    setTimeout(() => {
      Toast.show('تم بدء التسجيل', 'success');
    }, 1000);
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => SecuritySurveillancePage.init());
} else {
  SecuritySurveillancePage.init();
}
