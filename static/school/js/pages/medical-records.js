// Medical Records Page Controller
const MedicalRecordsPage = {
  records: [],

  init() {
    this.loadRecords();
    this.bindEvents();
  },

  loadRecords() {
    // Load medical records from API
    this.records = [
      {
        id: 1,
        student: 'أحمد محمد',
        type: 'checkup',
        typeName: 'فحص دوري',
        date: '2024-11-15',
        status: 'completed'
      },
      {
        id: 2,
        student: 'سارة علي',
        type: 'vaccination',
        typeName: 'تطعيم',
        date: '2024-11-14',
        status: 'completed'
      },
      {
        id: 3,
        student: 'كريم عبدالله',
        type: 'injury',
        typeName: 'إصابة رياضية',
        date: '2024-11-13',
        status: 'treatment'
      }
    ];
  },

  bindEvents() {
    // Emergency button
    const btnEmergency = document.getElementById('btn-emergency');
    if (btnEmergency) {
      btnEmergency.addEventListener('click', () => this.showEmergencyModal());
    }

    // Add record button
    const btnAdd = document.getElementById('btn-add-record');
    if (btnAdd) {
      btnAdd.addEventListener('click', () => this.showAddRecordModal());
    }

    // Record view buttons
    document.querySelectorAll('.medical-record-item').forEach(item => {
      const viewBtn = item.querySelector('[aria-label="عرض"]');
      if (viewBtn) {
        viewBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.viewRecord(item);
        });
      }
    });
  },

  showEmergencyModal() {
    Modal.show({
      title: 'حالة طارئة',
      size: 'large',
      content: `
        <div class="emergency-form">
          <div class="form-group">
            <label class="form-label form-label--required">نوع الحالة</label>
            <select class="form-select" name="type" required>
              <option value="">اختر نوع الحالة</option>
              <option value="injury">إصابة</option>
              <option value="illness">مرض مفاجئ</option>
              <option value="allergy">رد فعل تحسسي</option>
              <option value="other">أخرى</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الطالب/الموظف</label>
            <select class="form-select" name="person" required>
              <option value="">اختر الشخص</option>
              <option value="1">أحمد محمد</option>
              <option value="2">سارة علي</option>
              <option value="3">كريم عبدالله</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الوصف</label>
            <textarea class="form-input" name="description" rows="4" placeholder="وصف الحالة..." required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">الموقع</label>
            <input type="text" class="form-input" name="location" placeholder="موقع الحالة" />
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="notify" checked />
              <span class="form-check__label">إبلاغ الإدارة وأولياء الأمور</span>
            </label>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="ambulance" />
              <span class="form-check__label">طلب سيارة إسعاف</span>
            </label>
          </div>
        </div>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إرسال تنبيه', variant: 'danger', onClick: () => this.sendEmergencyAlert() }
      ]
    });
  },

  sendEmergencyAlert() {
    const form = document.querySelector('.emergency-form');
    if (!form) return;

    const formData = new FormData(form);
    const emergencyData = {
      type: formData.get('type'),
      person: formData.get('person'),
      description: formData.get('description'),
      location: formData.get('location'),
      notify: formData.get('notify') === 'on',
      ambulance: formData.get('ambulance') === 'on'
    };

    // Send emergency alert
    console.log('Emergency alert:', emergencyData);

    // Send push notifications
    if (emergencyData.notify) {
      NotificationsPage.sendPushNotification(
        'تنبيه طارئ',
        emergencyData.description
      );
    }

    Modal.close();
    Toast.show('تم إرسال التنبيه الطارئ', 'success');
  },

  showAddRecordModal() {
    Modal.show({
      title: 'إضافة سجل طبي',
      size: 'large',
      content: `
        <form class="medical-record-form" id="record-form">
          <div class="form-group">
            <label class="form-label form-label--required">نوع السجل</label>
            <select class="form-select" name="type" required>
              <option value="">اختر النوع</option>
              <option value="checkup">فحص دوري</option>
              <option value="vaccination">تطعيم</option>
              <option value="injury">إصابة</option>
              <option value="illness">مرض</option>
              <option value="medication">دواء</option>
              <option value="allergy">حساسية</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">الطالب/الموظف</label>
            <select class="form-select" name="person" required>
              <option value="">اختر الشخص</option>
              <option value="1">أحمد محمد</option>
              <option value="2">سارة علي</option>
              <option value="3">كريم عبدالله</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">التاريخ</label>
            <input type="date" class="form-input" name="date" />
          </div>
          <div class="form-group">
            <label class="form-label">الوصف</label>
            <textarea class="form-input" name="description" rows="4" placeholder="تفاصيل السجل..."></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">الملاحظات</label>
            <textarea class="form-input" name="notes" rows="2" placeholder="ملاحظات إضافية..."></textarea>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="notify" />
              <span class="form-check__label">إبلاغ ولي الأمر</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addRecord() }
      ]
    });
  },

  addRecord() {
    const form = document.getElementById('record-form');
    if (!form) return;

    const formData = new FormData(form);
    const recordData = {
      type: formData.get('type'),
      person: formData.get('person'),
      date: formData.get('date'),
      description: formData.get('description'),
      notes: formData.get('notes'),
      notify: formData.get('notify') === 'on'
    };

    console.log('Adding record:', recordData);

    Modal.close();
    Toast.show('تم إضافة السجل بنجاح', 'success');
  },

  viewRecord(item) {
    const student = item.querySelector('.medical-record-item__student').textContent;
    const type = item.querySelector('.medical-record-item__type').textContent;
    const date = item.querySelector('.medical-record-item__date').textContent;
    const status = item.querySelector('.badge').textContent;

    Modal.show({
      title: 'تفاصيل السجل الطبي',
      size: 'large',
      content: `
        <div class="medical-record-detail">
          <div class="medical-record-detail__main">
            <div class="medical-record-detail__section">
              <div class="medical-record-detail__section-title">معلومات أساسية</div>
              <div class="medical-record-detail__info-grid">
                <div class="medical-record-detail__info-item">
                  <div class="medical-record-detail__info-label">الطالب</div>
                  <div class="medical-record-detail__info-value">${student}</div>
                </div>
                <div class="medical-record-detail__info-item">
                  <div class="medical-record-detail__info-label">النوع</div>
                  <div class="medical-record-detail__info-value">${type}</div>
                </div>
                <div class="medical-record-detail__info-item">
                  <div class="medical-record-detail__info-label">التاريخ</div>
                  <div class="medical-record-detail__info-value">${date}</div>
                </div>
                <div class="medical-record-detail__info-item">
                  <div class="medical-record-detail__info-label">الحالة</div>
                  <div class="medical-record-detail__info-value">${status}</div>
                </div>
              </div>
            </div>
            <div class="medical-record-detail__section">
              <div class="medical-record-detail__section-title">الوصف</div>
              <p>تفاصيل السجل الطبي...</p>
            </div>
            <div class="medical-record-detail__section">
              <div class="medical-record-detail__section-title">الملاحظات</div>
              <p>ملاحظات إضافية...</p>
            </div>
          </div>
          <div class="medical-record-detail__sidebar">
            <div class="medical-record-detail__card">
              <div class="medical-record-detail__card-title">المقاييس الصحية</div>
              <div class="health-metrics">
                <div class="health-metric health-metric--normal">
                  <div class="health-metric__label">الوزن</div>
                  <div class="health-metric__value">65</div>
                  <div class="health-metric__unit">كغ</div>
                </div>
                <div class="health-metric health-metric--normal">
                  <div class="health-metric__label">الطول</div>
                  <div class="health-metric__value">170</div>
                  <div class="health-metric__unit">سم</div>
                </div>
                <div class="health-metric health-metric--normal">
                  <div class="health-metric__label">ضغط الدم</div>
                  <div class="health-metric__value">120/80</div>
                  <div class="health-metric__unit">مم زئبق</div>
                </div>
                <div class="health-metric health-metric--normal">
                  <div class="health-metric__label">نبض القلب</div>
                  <div class="health-metric__value">72</div>
                  <div class="health-metric__unit">نبضة/دقيقة</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      `,
      actions: [
        { text: 'إغلاق', variant: 'secondary' },
        { text: 'طباعة', variant: 'secondary' }
      ]
    });
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => MedicalRecordsPage.init());
} else {
  MedicalRecordsPage.init();
}
