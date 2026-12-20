// Notifications Page Controller
const NotificationsPage = {
  notifications: [],

  init() {
    this.loadNotifications();
    this.bindEvents();
    this.requestNotificationPermission();
  },

  loadNotifications() {
    // Load notifications from API or local storage
    this.notifications = [
      {
        id: 1,
        type: 'academic',
        title: 'درجة اختبار الرياضيات',
        message: 'تم إصدار درجات اختبار الرياضيات للصف العاشر. متوسط الصف: 85%',
        recipient: 'students',
        read: false,
        time: new Date(Date.now() - 5 * 60 * 1000)
      },
      {
        id: 2,
        type: 'attendance',
        title: 'غياب طالب',
        message: 'الطالب أحمد محمد غائب اليوم دون عذر مسبق. يرجى التواصل مع ولي الأمر.',
        recipient: 'teachers',
        read: false,
        time: new Date(Date.now() - 15 * 60 * 1000)
      },
      {
        id: 3,
        type: 'finance',
        title: 'تذكير بالرسوم',
        message: 'موعد استحقاق الرسوم الدراسية للفصل الثاني يتبقى 7 أيام.',
        recipient: 'parents',
        read: true,
        time: new Date(Date.now() - 60 * 60 * 1000)
      },
      {
        id: 4,
        type: 'behavior',
        title: 'إنجاز طالب',
        message: 'حصلت سارة علي على شهادة التميز في مسابقة الرياضيات.',
        recipient: 'students,parents',
        read: true,
        time: new Date(Date.now() - 3 * 60 * 60 * 1000)
      },
      {
        id: 5,
        type: 'general',
        title: 'إعلان عام',
        message: 'تم تحديث سياسة الاستخدام للنظام. يرجى مراجعة المستند الجديد.',
        recipient: 'all',
        read: true,
        time: new Date(Date.now() - 24 * 60 * 60 * 1000)
      }
    ];
  },

  bindEvents() {
    // Mark all as read
    const btnMarkAllRead = document.getElementById('btn-mark-all-read');
    if (btnMarkAllRead) {
      btnMarkAllRead.addEventListener('click', () => this.markAllAsRead());
    }

    // Create notification
    const btnCreate = document.getElementById('btn-create-notification');
    if (btnCreate) {
      btnCreate.addEventListener('click', () => this.showCreateModal());
    }

    // Filter changes
    const typeFilter = document.getElementById('notification-type');
    const statusFilter = document.getElementById('notification-status');
    const recipientFilter = document.getElementById('notification-recipient');
    const dateFilter = document.getElementById('notification-date');

    [typeFilter, statusFilter, recipientFilter, dateFilter].forEach(filter => {
      if (filter) {
        filter.addEventListener('change', () => this.filterNotifications());
      }
    });

    // Notification item clicks
    document.querySelectorAll('.notification-item').forEach(item => {
      item.addEventListener('click', (e) => {
        if (!e.target.closest('.notification-item__actions')) {
          const id = parseInt(item.dataset.id);
          this.viewNotification(id);
        }
      });
    });
  },

  requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission().then(permission => {
        if (permission === 'granted') {
          Toast.show('تم تفعيل الإشعارات الفورية', 'success');
        }
      });
    }
  },

  sendPushNotification(title, body, options = {}) {
    if ('Notification' in window && Notification.permission === 'granted') {
      const notification = new Notification(title, {
        body: body,
        icon: '/icons/notification-icon.png',
        badge: '/icons/badge-icon.png',
        ...options
      });

      notification.onclick = () => {
        window.focus();
        notification.close();
      };

      return notification;
    } else if ('Notification' in window && Notification.permission !== 'denied') {
      Notification.requestPermission().then(permission => {
        if (permission === 'granted') {
          this.sendPushNotification(title, body, options);
        }
      });
    }
  },

  markAllAsRead() {
    this.notifications.forEach(n => n.read = true);
    document.querySelectorAll('.notification-item--unread').forEach(item => {
      item.classList.remove('notification-item--unread');
    });
    Toast.show('تم تعريف جميع الإشعارات كمقروءة', 'success');
  },

  showCreateModal() {
    Modal.show({
      title: 'إشعار جديد',
      size: 'large',
      content: `
        <form class="notification-form" id="notification-form">
          <div class="form-group">
            <label class="form-label form-label--required">نوع الإشعار</label>
            <select class="form-select" name="type" required>
              <option value="academic">أكاديمي</option>
              <option value="attendance">حضور</option>
              <option value="finance">مالي</option>
              <option value="behavior">سلوك</option>
              <option value="general">عام</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">العنوان</label>
            <input type="text" class="form-input" name="title" placeholder="عنوان الإشعار" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">المحتوى</label>
            <textarea class="form-input" name="message" rows="4" placeholder="محتوى الإشعار" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label form-label--required">المستلمين</label>
            <select class="form-select" name="recipient" required>
              <option value="students">الطلاب</option>
              <option value="teachers">المعلمون</option>
              <option value="parents">أولياء الأمور</option>
              <option value="admin">الإدارة</option>
              <option value="all">الجميع</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">الجدولة</label>
            <div class="form-row">
              <input type="datetime-local" class="form-input" name="scheduled" />
            </div>
          </div>
          <div class="form-group">
            <label class="form-check">
              <input type="checkbox" class="form-check__input" name="push" checked />
              <span class="form-check__label">إرسال كإشعار فوري (Push Notification)</span>
            </label>
          </div>
        </form>
      `,
      actions: [
        { text: 'إلغاء', variant: 'secondary' },
        { text: 'إرسال', variant: 'primary', onClick: () => this.createNotification() }
      ]
    });
  },

  createNotification() {
    const form = document.getElementById('notification-form');
    if (!form) return;

    const formData = new FormData(form);
    const notification = {
      type: formData.get('type'),
      title: formData.get('title'),
      message: formData.get('message'),
      recipient: formData.get('recipient'),
      scheduled: formData.get('scheduled'),
      push: formData.get('push') === 'on',
      read: false,
      time: new Date()
    };

    // Add to notifications list
    this.notifications.unshift(notification);

    // Send push notification if enabled
    if (notification.push) {
      this.sendPushNotification(notification.title, notification.message);
    }

    Modal.close();
    Toast.show('تم إرسال الإشعار بنجاح', 'success');

    // Refresh the list
    this.filterNotifications();
  },

  viewNotification(id) {
    const notification = this.notifications.find(n => n.id === id);
    if (!notification) return;

    // Mark as read
    notification.read = true;
    const item = document.querySelector(`.notification-item[data-id="${id}"]`);
    if (item) {
      item.classList.remove('notification-item--unread');
    }

    Modal.show({
      title: notification.title,
      size: 'large',
      content: `
        <div class="notification-detail">
          <div class="notification-detail__header">
            <div class="notification-detail__icon notification-item__icon--${notification.type}">
              <svg class="icon-lg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                ${this.getIconByType(notification.type)}
              </svg>
            </div>
            <div>
              <div class="notification-detail__title">${notification.title}</div>
              <div class="notification-detail__meta">
                <span>${this.formatTime(notification.time)}</span>
                <span>•</span>
                <span>${this.getTypeLabel(notification.type)}</span>
                <span>•</span>
                <span>${this.getRecipientLabel(notification.recipient)}</span>
              </div>
            </div>
          </div>
          <div class="notification-detail__body">
            ${notification.message}
          </div>
          <div class="notification-detail__actions">
            <button class="btn btn--secondary" onclick="Modal.close()">إغلاق</button>
            <button class="btn btn--primary" onclick="NotificationsPage.shareNotification(${id})">مشاركة</button>
          </div>
        </div>
      `
    });
  },

  shareNotification(id) {
    const notification = this.notifications.find(n => n.id === id);
    if (!notification) return;

    if (navigator.share) {
      navigator.share({
        title: notification.title,
        text: notification.message
      });
    } else {
      Toast.show('المشاركة غير مدعومة في هذا المتصفح', 'error');
    }
  },

  filterNotifications() {
    const type = document.getElementById('notification-type')?.value || 'all';
    const status = document.getElementById('notification-status')?.value || 'all';
    const recipient = document.getElementById('notification-recipient')?.value || 'all';

    document.querySelectorAll('.notification-item').forEach(item => {
      const id = parseInt(item.dataset.id);
      const notification = this.notifications.find(n => n.id === id);
      if (!notification) return;

      let visible = true;

      if (type !== 'all' && notification.type !== type) {
        visible = false;
      }

      if (status === 'unread' && notification.read) {
        visible = false;
      }

      if (status === 'read' && !notification.read) {
        visible = false;
      }

      if (recipient !== 'all' && !notification.recipient.includes(recipient)) {
        visible = false;
      }

      item.style.display = visible ? 'flex' : 'none';
    });
  },

  getIconByType(type) {
    const icons = {
      academic: '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/>',
      attendance: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
      finance: '<path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4z"/>',
      behavior: '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>',
      general: '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>'
    };
    return icons[type] || icons.general;
  },

  getTypeLabel(type) {
    const labels = {
      academic: 'أكاديمي',
      attendance: 'حضور',
      finance: 'مالي',
      behavior: 'سلوك',
      general: 'عام'
    };
    return labels[type] || 'عام';
  },

  getRecipientLabel(recipient) {
    const labels = {
      students: 'الطلاب',
      teachers: 'المعلمون',
      parents: 'أولياء الأمور',
      admin: 'الإدارة',
      all: 'الجميع'
    };
    return labels[recipient] || 'الجميع';
  },

  formatTime(date) {
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 1) return 'الآن';
    if (minutes < 60) return `منذ ${minutes} دقيقة`;
    if (hours < 24) return `منذ ${hours} ساعة`;
    if (days < 7) return `منذ ${days} يوم`;
    return date.toLocaleDateString('ar-EG');
  }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => NotificationsPage.init());
} else {
  NotificationsPage.init();
}
