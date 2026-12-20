window.NotificationSystem = (function(){
  const STORAGE_KEY = 'notifications';
  const MAX_NOTIFICATIONS = 50;
  
  const getNotifications = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveNotifications = (notifications) => {
    const limited = notifications.slice(-MAX_NOTIFICATIONS);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(limited));
  };
  
  const addNotification = (notification) => {
    const notifications = getNotifications();
    const newNotif = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      type: notification.type || 'info',
      title: notification.title || '',
      message: notification.message || '',
      timestamp: Date.now(),
      read: false,
      userId: notification.userId || null,
      link: notification.link || null,
      priority: notification.priority || 'normal'
    };
    notifications.push(newNotif);
    saveNotifications(notifications);
    showBrowserNotification(newNotif);
    return newNotif;
  };
  
  const markAsRead = (id) => {
    const notifications = getNotifications();
    const index = notifications.findIndex(n => n.id === id);
    if (index !== -1) {
      notifications[index].read = true;
      saveNotifications(notifications);
    }
  };
  
  const markAllAsRead = (userId) => {
    const notifications = getNotifications();
    notifications.forEach(n => {
      if (!userId || n.userId === userId) {
        n.read = true;
      }
    });
    saveNotifications(notifications);
  };
  
  const deleteNotification = (id) => {
    const notifications = getNotifications();
    const filtered = notifications.filter(n => n.id !== id);
    saveNotifications(filtered);
  };
  
  const getUnreadCount = (userId) => {
    const notifications = getNotifications();
    return notifications.filter(n => !n.read && (!userId || n.userId === userId)).length;
  };
  
  const getUserNotifications = (userId, limit = 20) => {
    const notifications = getNotifications();
    const userNotifs = userId 
      ? notifications.filter(n => !n.userId || n.userId === userId)
      : notifications;
    return userNotifs.slice(-limit).reverse();
  };
  
  const showBrowserNotification = (notification) => {
    if (!('Notification' in window)) return;
    
    if (Notification.permission === 'granted') {
      new Notification(notification.title, {
        body: notification.message,
        icon: '/assets/img/medical-icon.png',
        tag: notification.id
      });
    } else if (Notification.permission !== 'denied') {
      Notification.requestPermission();
    }
  };
  
  const requestPermission = () => {
    if ('Notification' in window) {
      Notification.requestPermission();
    }
  };
  
  const createAppointmentReminder = (patientId, staffName, appointmentDate) => {
    return addNotification({
      type: 'appointment',
      title: '📅 تذكير بموعد',
      message: `لديك موعد مع ${staffName} في ${new Date(appointmentDate).toLocaleDateString('ar-IQ')}`,
      userId: patientId,
      priority: 'high',
      link: '/pages/patients/patient.html'
    });
  };
  
  const createRequestUpdate = (patientId, staffName, status) => {
    const statusMap = {
      'new': 'تم استلام طلبك',
      'in_progress': 'قيد المعالجة',
      'confirmed': 'تم تأكيد طلبك',
      'completed': 'تم إكمال طلبك',
      'cancelled': 'تم إلغاء طلبك'
    };
    return addNotification({
      type: 'request',
      title: '📋 تحديث الطلب',
      message: `${statusMap[status] || status} - ${staffName}`,
      userId: patientId,
      priority: status === 'completed' ? 'high' : 'normal',
      link: '/pages/patients/patient.html'
    });
  };
  
  const createPaymentReminder = (patientId, amount, dueDate) => {
    return addNotification({
      type: 'payment',
      title: '💳 تذكير بالدفع',
      message: `فاتورة بقيمة ${amount.toLocaleString()} د.ع تستحق الدفع في ${new Date(dueDate).toLocaleDateString('ar-IQ')}`,
      userId: patientId,
      priority: 'high',
      link: '/pages/patients/patient.html'
    });
  };
  
  const createSystemAnnouncement = (title, message) => {
    return addNotification({
      type: 'system',
      title: title,
      message: message,
      priority: 'high',
      link: null
    });
  };
  
  const renderNotificationBell = (container, userId) => {
    container.innerHTML = '';
    const unreadCount = getUnreadCount(userId);
    
    const bell = document.createElement('button');
    bell.className = 'notification-bell';
    bell.innerHTML = `
      <span class="bell-icon">🔔</span>
      ${unreadCount > 0 ? `<span class="badge-count">${unreadCount}</span>` : ''}
    `;
    
    const dropdown = document.createElement('div');
    dropdown.className = 'notification-dropdown';
    dropdown.style.display = 'none';
    
    const notifications = getUserNotifications(userId, 10);
    if (notifications.length === 0) {
      dropdown.innerHTML = '<div class="no-notifications">لا توجد إشعارات</div>';
    } else {
      dropdown.innerHTML = notifications.map(n => `
        <div class="notification-item ${n.read ? 'read' : 'unread'}" data-id="${n.id}">
          <div class="notif-type">${n.type === 'appointment' ? '📅' : n.type === 'request' ? '📋' : n.type === 'payment' ? '💳' : 'ℹ️'}</div>
          <div class="notif-content">
            <div class="notif-title">${n.title}</div>
            <div class="notif-message">${n.message}</div>
            <div class="notif-time">${new Date(n.timestamp).toLocaleDateString('ar-IQ', { hour: '2-digit', minute: '2-digit' })}</div>
          </div>
          ${!n.read ? '<div class="unread-dot"></div>' : ''}
        </div>
      `).join('');
      
      if (unreadCount > 0) {
        const markAllBtn = document.createElement('button');
        markAllBtn.className = 'mark-all-read';
        markAllBtn.textContent = 'تحديد الكل كمقروء';
        markAllBtn.onclick = () => {
          markAllAsRead(userId);
          renderNotificationBell(container, userId);
        };
        dropdown.insertBefore(markAllBtn, dropdown.firstChild);
      }
    }
    
    bell.onclick = (e) => {
      e.stopPropagation();
      dropdown.style.display = dropdown.style.display === 'none' ? 'block' : 'none';
    };
    
    document.addEventListener('click', () => {
      dropdown.style.display = 'none';
    });
    
    dropdown.addEventListener('click', (e) => {
      const item = e.target.closest('.notification-item');
      if (item) {
        const id = item.dataset.id;
        markAsRead(id);
        if (item.onclick) item.onclick();
        renderNotificationBell(container, userId);
      }
    });
    
    container.appendChild(bell);
    container.appendChild(dropdown);
  };
  
  return {
    add: addNotification,
    markAsRead,
    markAllAsRead,
    delete: deleteNotification,
    getUnreadCount,
    getUserNotifications,
    requestPermission,
    createAppointmentReminder,
    createRequestUpdate,
    createPaymentReminder,
    createSystemAnnouncement,
    renderBell: renderNotificationBell
  };
})();
