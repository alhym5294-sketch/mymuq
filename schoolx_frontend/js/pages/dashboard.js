/* متحكم صفحة لوحة التحكم */
const DashboardPage = {
  init() {
    this.setGreeting();
    this.setDate();
    this.renderCalendar();
    this.renderCharts();
    this.bindActions();

    window.addEventListener('resize', Utils.debounce(() => this.renderCharts(), 250));
  },

  setGreeting() {
    const el = document.getElementById('dash-greeting');
    if (!el) return;
    const hour = new Date().getHours();
    let key = 'dashboard.greeting';
    if (hour >= 12 && hour < 17) key = 'dashboard.greetingAfternoon';
    if (hour >= 17) key = 'dashboard.greetingEvening';
    el.setAttribute('data-i18n', key);
    el.textContent = I18n.t(key);
  },

  setDate() {
    const el = document.getElementById('dash-date');
    if (el) el.textContent = Utils.formatDate(new Date());
  },

  renderCalendar() {
    const grid = document.getElementById('calendar-grid');
    if (!grid) return;

    const now = new Date();
    const year = now.getFullYear();
    const month = now.getMonth();
    const today = now.getDate();

    const monthEl = document.getElementById('calendar-month');
    if (monthEl) {
      monthEl.textContent = new Intl.DateTimeFormat(I18n.getLocale(), { month: 'long', year: 'numeric' }).format(now);
    }

    const dayNames = I18n.isRTL()
      ? ['ح', 'ن', 'ث', 'ر', 'خ', 'ج', 'س']
      : ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const eventDays = [14, 16, 22];

    let html = dayNames.map(d => `<div class="calendar-widget__day-name">${d}</div>`).join('');

    for (let i = 0; i < firstDay; i++) {
      html += `<div class="calendar-widget__day calendar-widget__day--other"></div>`;
    }

    for (let d = 1; d <= daysInMonth; d++) {
      const classes = ['calendar-widget__day'];
      if (d === today) classes.push('calendar-widget__day--today');
      if (eventDays.includes(d)) classes.push('calendar-widget__day--event');
      html += `<div class="${classes.join(' ')}">${d}</div>`;
    }

    grid.innerHTML = html;
  },

  renderCharts() {
    const enrollment = document.getElementById('chart-enrollment');
    if (enrollment) {
      const labels = I18n.isRTL()
        ? ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو']
        : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'];
      Charts.line(enrollment, {
        labels,
        datasets: [
          { data: [1180, 1210, 1245, 1280, 1310, 1347], fill: true },
          { data: [92, 95, 98, 101, 103, 108], color: getComputedStyle(document.documentElement).getPropertyValue('--color-chart-3').trim() }
        ]
      });
    }

    const attendance = document.getElementById('chart-attendance-donut');
    if (attendance) {
      Charts.doughnut(attendance, {
        data: [1248, 67, 32],
        labels: { center: I18n.t('common.today') }
      });
    }
  },

  bindActions() {
    document.getElementById('btn-refresh')?.addEventListener('click', () => {
      Toast.info(I18n.t('dashboard.refresh'), I18n.t('common.loading'));
      setTimeout(() => {
        this.renderCharts();
        Toast.success(I18n.t('dashboard.refresh'), 'تم التحديث بنجاح');
      }, 1000);
    });

    document.getElementById('btn-export')?.addEventListener('click', () => {
      Toast.info(I18n.t('common.export'), I18n.t('common.loading'));
      setTimeout(() => {
        Toast.success(I18n.t('common.export'), 'تم التصدير بنجاح');
      }, 1500);
    });

    Utils.$$('.quick-action').forEach(btn => {
      btn.addEventListener('click', () => {
        const action = btn.getAttribute('data-action');
        const actionRoutes = {
          'addStudent': 'students.html',
          'markAttendance': 'students.html',
          'collectFee': 'finance.html',
          'sendNotice': 'announcements.html'
        };
        const route = actionRoutes[action];
        if (route) {
          window.location.href = route;
        } else {
          Toast.info(I18n.t(`dashboard.qa.${action}`) || action);
        }
      });
    });
  }
};
