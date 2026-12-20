// Online Classes Page Controller
const OnlineClassesPage = {
  classes: [],
  currentRoom: null,

  init() {
    this.loadClasses();
    this.bindEvents();
    this.startPolling();
  },

  loadClasses() {
    // Load classes from API
    this.classes = [
      {
        id: 1,
        subject: 'الرياضيات',
        class: 'الصف العاشر - أ',
        teacher: 'أ. محمد علي',
        status: 'live',
        participants: 45,
        startTime: new Date(Date.now() - 25 * 60 * 1000)
      },
      {
        id: 2,
        subject: 'العلوم',
        class: 'الصف الحادي عشر - ب',
        teacher: 'أ. فاطمة حسن',
        status: 'live',
        participants: 38,
        startTime: new Date(Date.now() - 15 * 60 * 1000)
      },
      {
        id: 3,
        subject: 'اللغة الإنجليزية',
        class: 'الصف التاسع - ج',
        teacher: 'أ. سارة أحمد',
        status: 'live',
        participants: 32,
        startTime: new Date(Date.now() - 10 * 60 * 1000)
      }
    ];
  },

  bindEvents() {
    // Schedule class
    const btnSchedule = document.getElementById('btn-schedule');
    if (btnSchedule) {
      btnSchedule.addEventListener('click', () => this.showScheduleModal());
    }

    // Start class
    const btnStart = document.getElementById('btn-start-class');
    if (btnStart) {
      btnStart.addEventListener('click', () => this.showStartModal());
    }

    // Join live class
    document.querySelectorAll('.live-class-card .btn--primary').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const card = btn.closest('.live-class-card');
        this.joinLiveClass(card);
      });
    });

    // Watch recorded class
    document.querySelectorAll('.recorded-class-card').forEach(card => {
      card.addEventListener('click', () => this.watchRecordedClass(card));
    });
  },

  startPolling() {
    // Poll for live class updates every 30 seconds
    setInterval(() => {
      this.updateLiveClasses();
    }, 30000);
  },

  updateLiveClasses() {
    // Update participant counts and status
    // This would normally fetch from API
    console.log('Updating live classes...');
  },

  showScheduleModal() {
    Modal.show({
      title: 'جدولة درس جديد',
      size: 'large',
      content: `
        <form class="class-form" id="schedule-form">
          <div class="form-group">
            <label class="form-label form-label--required">المادة</label>
            <select class="form-select" name="subject" required>
              <option value="">اختر المادة</option>
              <option value="mathematics">الرياضيات</option>
              <option value="physics">الفيزياء</option>
              <option value="chemistry">الكيمياء</option>
              <option value="biology">الأحياء</option>
              <option value="english">اللغة الإنجليزية</option>
              <option value="arabic">اللغة العربية</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الصف</label>
            <select class="form-select" name="class" required>
              <option value="">اختر الصف</option>
              <option value="10a">الصف العاشر - أ</option>
              <option value="10b">الصف العاشر - ب</option>
              <option value="11a">الصف الحادي عشر - أ</option>
              <option value="11b">الصف الحادي عشر - ب</option>
              <option value="12a">الصف الثاني عشر - أ</option>
              <option value="12b">الصف الثاني عشر - ب</option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label form-label--required">التاريخ</label>
              <input type="date" class="form-input" name="date" required />
            </div>
            <div class="form-group">
              <label class="form-label form-label--required">الوقت</label>
              <input type="time" class="form-input" name="time" required />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">من</label>
              <input type="time" class="form-input" name="startTime" value="09:00" />
            </div>
            <div class="form-group">
              <label class="form-label">إلى</label>
              <input type="time" class="form-input" name="endTime" value="10:00" />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea class="form-input" name="description" rows="3" placeholder="وصف الدرس"></textarea>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="record" checked />
              <span class="form-check__label">تسجيل الدرس تلقائياً</span>
            </label>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="notify" checked />
              <span class="form-check__label">إرسال إشعار للطلاب</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'جدولة', variant: 'primary', onClick: () => this.scheduleClass() }
      ]
    });
  },

  scheduleClass() {
    const form = document.getElementById('schedule-form');
    if (!form) return;

    const formData = new FormData(form);
    const classData = {
      subject: formData.get('subject'),
      class: formData.get('class'),
      date: formData.get('date'),
      time: formData.get('time'),
      startTime: formData.get('startTime'),
      endTime: formData.get('endTime'),
      description: formData.get('description'),
      record: formData.get('record') === 'on',
      notify: formData.get('notify') === 'on'
    };

    // Send to API
    console.log('Scheduling class:', classData);

    Modal.close();
    Toast.show('تم جدولة الدرس بنجاح', 'success');

    // Send notification if enabled
    if (classData.notify) {
      NotificationsPage.sendPushNotification(
        'درس جديد مجدول',
        `تم جدولة درس ${classData.subject} في ${classData.date}`
      );
    }
  },

  showStartModal() {
    Modal.show({
      title: 'بدء درس مباشر',
      size: 'large',
      content: `
        <form class="class-form" id="start-form">
          <div class="form-group">
            <label class="form-label form-label--required">المادة</label>
            <select class="form-select" name="subject" required>
              <option value="">اختر المادة</option>
              <option value="mathematics">الرياضيات</option>
              <option value="physics">الفيزياء</option>
              <option value="chemistry">الكيمياء</option>
              <option value="biology">الأحياء</option>
              <option value="english">اللغة الإنجليزية</option>
              <option value="arabic">اللغة العربية</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الصف</label>
            <select class="form-select" name="class" required>
              <option value="">اختر الصف</option>
              <option value="10a">الصف العاشر - أ</option>
              <option value="10b">الصف العاشر - ب</option>
              <option value="11a">الصف الحادي عشر - أ</option>
              <option value="11b">الصف الحادي عشر - ب</option>
              <option value="12a">الصف الثاني عشر - أ</option>
              <option value="12b">الصف الثاني عشر - ب</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">عنوان الدرس</label>
            <input type="text" class="form-input" name="title" placeholder="عنوان الدرس" />
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="record" checked />
              <span class="form-check__label">تسجيل الدرس</span>
            </label>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="notify" checked />
              <span class="form-check__label">إرسال إشعار فوري للطلاب</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'بدء الدرس', variant: 'primary', onClick: () => this.startLiveClass() }
      ]
    });
  },

  startLiveClass() {
    const form = document.getElementById('start-form');
    if (!form) return;

    const formData = new FormData(form);
    const classData = {
      subject: formData.get('subject'),
      class: formData.get('class'),
      title: formData.get('title'),
      record: formData.get('record') === 'on',
      notify: formData.get('notify') === 'on'
    };

    // Create room and join
    this.createVideoRoom(classData);

    Modal.close();
    Toast.show('جاري بدء الدرس...', 'info');

    // Send notification if enabled
    if (classData.notify) {
      NotificationsPage.sendPushNotification(
        'درس مباشر بدأ الآن',
        `انضم إلى درس ${classData.subject} الآن`
      );
    }
  },

  joinLiveClass(card) {
    const subject = card.querySelector('.live-class-card__subject').textContent;
    const classInfo = card.querySelector('.live-class-card__class').textContent;

    this.createVideoRoom({ subject, class: classInfo });
  },

  createVideoRoom(classData) {
    // Open video room modal
    Modal.show({
      title: classData.subject || 'الدرس المباشر',
      size: 'fullscreen',
      content: `
        <div class="video-room">
          <div class="video-room__main">
            <div class="video-room__screen">
              <div class="video-placeholder">
                <svg class="icon-xl" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
                <p>شاشة الدرس الرئيسية</p>
              </div>
            </div>
            <div class="video-room__participants">
              <div class="video-participant">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                <div class="video-participant__name">أنت</div>
              </div>
              <div class="video-participant">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                <div class="video-participant__name">طالب 1</div>
              </div>
              <div class="video-participant">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                <div class="video-participant__name">طالب 2</div>
              </div>
              <div class="video-participant">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                <div class="video-participant__name">طالب 3</div>
              </div>
            </div>
            <div class="video-control-bar">
              <button class="video-control-btn" title="麦克风">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
              </button>
              <button class="video-control-btn" title="摄像头">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
              </button>
              <button class="video-control-btn" title="屏幕共享">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
              </button>
              <button class="video-control-btn video-control-btn--danger" title="结束通话">
                <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.68 13.31a16 16 0 0 0 3.41 2.6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7 2 2 0 0 1 1.72 2v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.42 19.42 0 0 1-3.33-2.67m-2.67-3.34a19.79 19.79 0 0 1-3.07-8.63A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91"/><line x1="23" y1="1" x2="1" y2="23"/></svg>
              </button>
            </div>
          </div>
          <div class="video-room__sidebar">
            <div class="video-room__chat">
              <div class="chat-message">
                <div class="chat-message__author">طالب 1</div>
                <div class="chat-message__text">مرحباً</div>
              </div>
              <div class="chat-message">
                <div class="chat-message__author">المعلم</div>
                <div class="chat-message__text">أهلاً بكم جميعاً</div>
              </div>
            </div>
            <div class="video-room__controls">
              <input type="text" class="form-input" placeholder="اكتب رسالة..." />
              <button class="btn btn--primary btn--block">إرسال</button>
            </div>
          </div>
        </div>
      `,
      actions: []
    });
  },

  watchRecordedClass(card) {
    const subject = card.querySelector('.recorded-class-card__subject').textContent;
    const classInfo = card.querySelector('.recorded-class-card__class').textContent;

    Modal.show({
      title: subject,
      size: 'large',
      content: `
        <div class="video-player">
          <div class="video-player__container">
            <div class="video-placeholder">
              <svg class="icon-xl" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
              <p>مشغل الفيديو</p>
            </div>
          </div>
          <div class="video-player__info">
            <h3>${subject}</h3>
            <p>${classInfo}</p>
          </div>
        </div>
      `,
      actions: [
        { text: 'إغلاق', variant: 'secondary' }
      ]
    });
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => OnlineClassesPage.init());
} else {
  OnlineClassesPage.init();
}
