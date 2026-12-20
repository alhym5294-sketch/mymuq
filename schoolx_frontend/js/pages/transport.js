// Transport Page Controller
const TransportPage = {
  buses: [],
  routes: [],

  init() {
    this.loadBuses();
    this.loadRoutes();
    this.bindEvents();
    this.startTracking();
  },

  loadBuses() {
    // Load buses from API
    this.buses = [
      {
        id: 1,
        number: 'حافلة 1',
        route: 'خط المنطقة الشمالية',
        driver: 'محمد علي',
        status: 'active',
        students: 24,
        location: 'المدرسة',
        eta: '8:30 ص'
      },
      {
        id: 2,
        number: 'حافلة 2',
        route: 'خط المنطقة الجنوبية',
        driver: 'أحمد حسن',
        status: 'active',
        students: 28,
        location: 'في الطريق',
        eta: '8:45 ص'
      }
    ];
  },

  loadRoutes() {
    // Load routes from API
    this.routes = [
      {
        id: 1,
        name: 'خط المنطقة الشمالية',
        stops: [
          { name: 'المدرسة', time: '8:00 ص' },
          { name: 'محطة 1', time: '8:10 ص' },
          { name: 'محطة 2', time: '8:20 ص' },
          { name: 'محطة 3', time: '8:30 ص' }
        ]
      }
    ];
  },

  bindEvents() {
    // Add route button
    const btnAddRoute = document.getElementById('btn-add-route');
    if (btnAddRoute) {
      btnAddRoute.addEventListener('click', () => this.showAddRouteModal());
    }

    // Add bus button
    const btnAddBus = document.getElementById('btn-add-bus');
    if (btnAddBus) {
      btnAddBus.addEventListener('click', () => this.showAddBusModal());
    }

    // Bus actions
    document.querySelectorAll('.bus-item').forEach(item => {
      const trackBtn = item.querySelector('[aria-label="تتبع"]');
      const contactBtn = item.querySelector('[aria-label="تواصل"]');

      if (trackBtn) {
        trackBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.trackBus(item);
        });
      }

      if (contactBtn) {
        contactBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.contactDriver(item);
        });
      }
    });
  },

  startTracking() {
    // Update bus locations every 30 seconds
    setInterval(() => {
      this.updateBusLocations();
    }, 30000);
  },

  updateBusLocations() {
    // Update bus locations from GPS
    console.log('Updating bus locations...');
  },

  showAddRouteModal() {
    Modal.show({
      title: 'إضافة خط جديد',
      size: 'large',
      content: `
        <form class="route-form" id="route-form">
          <div class="form-group">
            <label class="form-label form-label--required">اسم الخط</label>
            <input type="text" class="form-input" name="name" placeholder="مثال: خط المنطقة الشمالية" required />
          </div>
          <div class="form-group">
            <label class="form-label">المحطات</label>
            <div class="route-stops-form">
              <div class="route-stop-form-item">
                <input type="text" class="form-input" placeholder="اسم المحطة" />
                <input type="time" class="form-input" placeholder="الوقت" />
                <button type="button" class="btn btn--ghost btn--icon" aria-label="حذف">
                  <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
              </div>
            </div>
            <button type="button" class="btn btn--ghost btn--sm" id="add-stop-btn">
              <svg class="icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
              إضافة محطة
            </button>
          </div>
          <div class="form-group">
            <label class="form-label">الحافلة المخصصة</label>
            <select class="form-select" name="bus">
              <option value="">اختر حافلة</option>
              <option value="1">حافلة 1</option>
              <option value="2">حافلة 2</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="active" checked />
              <span class="form-check__label">تفعيل الخط فوراً</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addRoute() }
      ]
    });

    // Add stop button
    const addStopBtn = document.getElementById('add-stop-btn');
    if (addStopBtn) {
      addStopBtn.addEventListener('click', () => this.addStopField());
    }
  },

  addStopField() {
    const stopsForm = document.querySelector('.route-stops-form');
    if (!stopsForm) return;

    const stopItem = document.createElement('div');
    stopItem.className = 'route-stop-form-item';
    stopItem.innerHTML = `
      <input type="text" class="form-input" placeholder="اسم المحطة" />
      <input type="time" class="form-input" placeholder="الوقت" />
      <button type="button" class="btn btn--ghost btn--icon" aria-label="حذف">
        <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
      </button>
    `;

    stopsForm.appendChild(stopItem);

    // Add delete handler
    const deleteBtn = stopItem.querySelector('button');
    deleteBtn.addEventListener('click', () => {
      stopItem.remove();
    });
  },

  addRoute() {
    const form = document.getElementById('route-form');
    if (!form) return;

    const formData = new FormData(form);
    const routeData = {
      name: formData.get('name'),
      bus: formData.get('bus'),
      active: formData.get('active') === 'on'
    };

    // Collect stops
    const stopItems = document.querySelectorAll('.route-stop-form-item');
    const stops = [];
    stopItems.forEach(item => {
      const inputs = item.querySelectorAll('input');
      if (inputs[0].value) {
        stops.push({
          name: inputs[0].value,
          time: inputs[1].value
        });
      }
    });
    routeData.stops = stops;

    console.log('Adding route:', routeData);

    Modal.close();
    Toast.show('تم إضافة الخط بنجاح', 'success');
  },

  showAddBusModal() {
    Modal.show({
      title: 'إضافة حافلة جديدة',
      size: 'large',
      content: `
        <form class="bus-form" id="bus-form">
          <div class="form-group">
            <label class="form-label form-label--required">رقم الحافلة</label>
            <input type="text" class="form-input" name="number" placeholder="مثال: حافلة 3" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">السائق</label>
            <input type="text" class="form-input" name="driver" placeholder="اسم السائق" required />
          </div>
          <div class="form-group">
            <label class="form-label">رقم الهاتف</label>
            <input type="tel" class="form-input" name="phone" placeholder="07xxxxxxxxx" />
          </div>
          <div class="form-group">
            <label class="form-label">السعة</label>
            <input type="number" class="form-input" name="capacity" placeholder="عدد الطلاب" value="30" />
          </div>
          <div class="form-group">
            <label class="form-label">رقم اللوحة</label>
            <input type="text" class="form-input" name="plate" placeholder="رقم اللوحة" />
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="gps" checked />
              <span class="form-check__label">مزودة بنظام GPS</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إضافة', variant: 'primary', onClick: () => this.addBus() }
      ]
    });
  },

  addBus() {
    const form = document.getElementById('bus-form');
    if (!form) return;

    const formData = new FormData(form);
    const busData = {
      number: formData.get('number'),
      driver: formData.get('driver'),
      phone: formData.get('phone'),
      capacity: formData.get('capacity'),
      plate: formData.get('plate'),
      gps: formData.get('gps') === 'on'
    };

    console.log('Adding bus:', busData);

    Modal.close();
    Toast.show('تم إضافة الحافلة بنجاح', 'success');
  },

  trackBus(item) {
    const busNumber = item.querySelector('.bus-item__number').textContent;
    const route = item.querySelector('.bus-item__route').textContent;

    Modal.show({
      title: `تتبع ${busNumber}`,
      size: 'large',
      content: `
        <div class="bus-tracking-detail">
          <div class="bus-tracking-detail__info">
            <div class="bus-tracking-detail__item">
              <span class="bus-tracking-detail__label">الحافلة:</span>
              <span class="bus-tracking-detail__value">${Utils.escapeHtml(busNumber)}</span>
            </div>
            <div class="bus-tracking-detail__item">
              <span class="bus-tracking-detail__label">الخط:</span>
              <span class="bus-tracking-detail__value">${Utils.escapeHtml(route)}</span>
            </div>
            <div class="bus-tracking-detail__item">
              <span class="bus-tracking-detail__label">الموقع الحالي:</span>
              <span class="bus-tracking-detail__value">المدرسة</span>
            </div>
            <div class="bus-tracking-detail__item">
              <span class="bus-tracking-detail__label">السرعة:</span>
              <span class="bus-tracking-detail__value">40 كم/س</span>
            </div>
          </div>
          <div class="bus-tracking-detail__map">
            <div class="map-placeholder">
              <svg class="icon-xl" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s-8-4.5-8-11.8A8 8 0 0 1 12 3a8 8 0 0 1 8 7.2c0 7.3-8 11.8-8 11.8z"/><circle cx="12" cy="10" r="3"/></svg>
              <p>خريطة التتبع المباشر</p>
            </div>
          </div>
        </div>
      `,
      actions: [
        { text: 'إغلاق', variant: 'secondary' }
      ]
    });
  },

  contactDriver(item) {
    const driver = item.querySelector('.bus-item__driver').textContent;
    const busNumber = item.querySelector('.bus-item__number').textContent;

    Modal.show({
      title: 'تواصل مع السائق',
      content: `
        <div class="driver-contact">
          <div class="driver-contact__info">
            <div class="driver-contact__driver">${Utils.escapeHtml(driver)}</div>
            <div class="driver-contact__bus">${Utils.escapeHtml(busNumber)}</div>
          </div>
          <div class="driver-contact__actions">
            <button class="btn btn--primary btn--block" onclick="TransportPage.makeCall()">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>
              <span>اتصال</span>
            </button>
            <button class="btn btn--secondary btn--block" onclick="TransportPage.sendMessage()">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
              <span>رسالة</span>
            </button>
          </div>
        </div>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' }
      ]
    });
  },

  makeCall() {
    Toast.show('جاري الاتصال...', 'info');
    Modal.close();
  },

  sendMessage() {
    Modal.show({
      title: 'إرسال رسالة',
      content: `
        <form class="message-form">
          <div class="form-group">
            <label class="form-label">الرسالة</label>
            <textarea class="form-input" rows="4" placeholder="اكتب رسالتك هنا..."></textarea>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إرسال', variant: 'primary', onClick: () => {
          Toast.show('تم إرسال الرسالة', 'success');
          Modal.close();
        }}
      ]
    });
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => TransportPage.init());
} else {
  TransportPage.init();
}
