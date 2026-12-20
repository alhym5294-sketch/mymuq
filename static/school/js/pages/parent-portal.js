// Parent Portal Page Controller
const ParentPortalPage = {
  children: [],
  selectedChild: null,

  init() {
    this.loadChildren();
    this.bindEvents();
  },

  loadChildren() {
    // Load children from API
    this.children = [
      {
        id: 1,
        name: 'أحمد محمد',
        grade: 'الصف العاشر - أ',
        studentId: '12345',
        gpa: 87.5,
        attendance: { present: 92, absent: 5, late: 3 }
      },
      {
        id: 2,
        name: 'سارة محمد',
        grade: 'الصف السابع - ب',
        studentId: '12346',
        gpa: 91.2,
        attendance: { present: 95, absent: 3, late: 2 }
      }
    ];
    this.selectedChild = this.children[0];
  },

  bindEvents() {
    // Communication button
    const btnCommunication = document.getElementById('btn-communication');
    if (btnCommunication) {
      btnCommunication.addEventListener('click', () => this.showCommunicationModal());
    }

    // Appointment button
    const btnAppointment = document.getElementById('btn-appointment');
    if (btnAppointment) {
      btnAppointment.addEventListener('click', () => this.showAppointmentModal());
    }

    // Child card selection
    document.querySelectorAll('.child-card').forEach(card => {
      card.addEventListener('click', () => {
        this.selectChild(card);
      });
    });

    // Communication items
    document.querySelectorAll('.communication-item').forEach(item => {
      const viewBtn = item.querySelector('[aria-label="عرض"]');
      if (viewBtn) {
        viewBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.viewCommunication(item);
        });
      }
    });
  },

  selectChild(card) {
    // Update selection
    document.querySelectorAll('.child-card').forEach(c => {
      c.classList.remove('child-card--active');
    });
    card.classList.add('child-card--active');

    // Load child data
    const childName = card.querySelector('.child-card__name').textContent;
    this.selectedChild = this.children.find(c => c.name === childName);

    // Update UI with child data
    this.updateChildData();
  },

  updateChildData() {
    // Update performance, attendance, etc. with selected child data
    console.log('Loading data for:', this.selectedChild);
  },

  showCommunicationModal() {
    Modal.show({
      title: 'مراسلة المدرسة',
      size: 'large',
      content: `
        <form class="communication-form" id="comm-form">
          <div class="form-group">
            <label class="form-label form-label--required">المستلم</label>
            <select class="form-select" name="recipient" required>
              <option value="">اختر المستلم</option>
              <option value="admin">الإدارة</option>
              <option value="teacher">المعلم</option>
              <option value="finance">القسم المالي</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الموضوع</label>
            <input type="text" class="form-input" name="subject" placeholder="موضوع الرسالة" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الرسالة</label>
            <textarea class="form-input" name="message" rows="6" placeholder="اكتب رسالتك هنا..." required></textarea>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="urgent" />
              <span class="form-check__label">رسالة عاجلة</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إرسال', variant: 'primary', onClick: () => this.sendCommunication() }
      ]
    });
  },

  sendCommunication() {
    const form = document.getElementById('comm-form');
    if (!form) return;

    const formData = new FormData(form);
    const commData = {
      recipient: formData.get('recipient'),
      subject: formData.get('subject'),
      message: formData.get('message'),
      urgent: formData.get('urgent') === 'on'
    };

    console.log('Sending communication:', commData);

    Modal.close();
    Toast.show('تم إرسال الرسالة بنجاح', 'success');
  },

  showAppointmentModal() {
    Modal.show({
      title: 'حجز موعد',
      size: 'large',
      content: `
        <form class="appointment-form" id="appointment-form">
          <div class="form-group">
            <label class="form-label form-label--required">السبب</label>
            <select class="form-select" name="reason" required>
              <option value="">اختر السبب</option>
              <option value="academic">استشارة أكاديمية</option>
              <option value="behavior">سلوك الطالب</option>
              <option value="financial">استفسار مالي</option>
              <option value="other">أخرى</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">المعلم/المسؤول</label>
            <select class="form-select" name="teacher" required>
              <option value="">اختر المعلم</option>
              <option value="1">أ. محمد علي</option>
              <option value="2">أ. فاطمة حسن</option>
              <option value="3">الإدارة</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">التاريخ</label>
            <input type="date" class="form-input" name="date" required />
          </div>
          <div class="form-group">
            <label class="form-label">الوقت المفضل</label>
            <div class="appointment-slots">
              <div class="appointment-slot" onclick="ParentPortalPage.selectSlot(this)">
                <div class="appointment-slot__time">8:00 ص</div>
                <div class="appointment-slot__status">متاح</div>
              </div>
              <div class="appointment-slot" onclick="ParentPortalPage.selectSlot(this)">
                <div class="appointment-slot__time">9:00 ص</div>
                <div class="appointment-slot__status">متاح</div>
              </div>
              <div class="appointment-slot appointment-slot--unavailable">
                <div class="appointment-slot__time">10:00 ص</div>
                <div class="appointment-slot__status">محجوز</div>
              </div>
              <div class="appointment-slot" onclick="ParentPortalPage.selectSlot(this)">
                <div class="appointment-slot__time">11:00 ص</div>
                <div class="appointment-slot__status">متاح</div>
              </div>
              <div class="appointment-slot" onclick="ParentPortalPage.selectSlot(this)">
                <div class="appointment-slot__time">1:00 م</div>
                <div class="appointment-slot__status">متاح</div>
              </div>
              <div class="appointment-slot" onclick="ParentPortalPage.selectSlot(this)">
                <div class="appointment-slot__time">2:00 م</div>
                <div class="appointment-slot__status">متاح</div>
              </div>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">ملاحظات</label>
            <textarea class="form-input" name="notes" rows="3" placeholder="أي ملاحظات إضافية..."></textarea>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'حجز', variant: 'primary', onClick: () => this.bookAppointment() }
      ]
    });
  },

  selectSlot(slot) {
    if (slot.classList.contains('appointment-slot--unavailable')) return;

    document.querySelectorAll('.appointment-slot').forEach(s => {
      s.classList.remove('appointment-slot--selected');
    });
    slot.classList.add('appointment-slot--selected');
  },

  bookAppointment() {
    const form = document.getElementById('appointment-form');
    if (!form) return;

    const formData = new FormData(form);
    const selectedSlot = document.querySelector('.appointment-slot--selected');
    
    if (!selectedSlot) {
      Toast.show('يرجى اختيار وقت الموعد', 'error');
      return;
    }

    const appointmentData = {
      reason: formData.get('reason'),
      teacher: formData.get('teacher'),
      date: formData.get('date'),
      time: selectedSlot.querySelector('.appointment-slot__time').textContent,
      notes: formData.get('notes')
    };

    console.log('Booking appointment:', appointmentData);

    Modal.close();
    Toast.show('تم حجز الموعد بنجاح', 'success');

    // Send notification
    NotificationsPage.sendPushNotification(
      'موعد جديد محجوز',
      `تم حجز موعد في ${appointmentData.time}`
    );
  },

  viewCommunication(item) {
    const title = item.querySelector('.communication-item__title').textContent;
    const message = item.querySelector('.communication-item__message').textContent;
    const date = item.querySelector('.communication-item__date').textContent;

    Modal.show({
      title: title,
      size: 'large',
      content: `
        <div class="communication-detail">
          <div class="communication-detail__meta">
            <span>${date}</span>
          </div>
          <div class="communication-detail__message">
            ${message}
          </div>
        </div>
      `,
      actions: [
        { text: 'إغلاق', variant: 'secondary' },
        { text: 'رد', variant: 'primary' }
      ]
    });

    // Mark as read
    item.classList.remove('communication-item--unread');
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => ParentPortalPage.init());
} else {
  ParentPortalPage.init();
}
