window.SmartReminders = (function(){
  const STORAGE_KEY = 'reminders';
  
  const getReminders = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveReminders = (reminders) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(reminders));
  };
  
  const createReminder = (reminder) => {
    const reminders = getReminders();
    
    const newReminder = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      type: reminder.type || 'appointment',
      title: reminder.title || '',
      description: reminder.description || '',
      userId: reminder.userId || null,
      scheduledFor: reminder.scheduledFor,
      repeat: reminder.repeat || 'none',
      repeatInterval: reminder.repeatInterval || null,
      medications: reminder.medications || [],
      completed: false,
      completedAt: null,
      snoozedUntil: null,
      notificationSent: false,
      createdAt: Date.now()
    };
    
    reminders.push(newReminder);
    saveReminders(reminders);
    
    return newReminder;
  };
  
  const getUserReminders = (userId) => {
    const reminders = getReminders();
    return reminders.filter(r => r.userId === userId);
  };
  
  const getActiveReminders = (userId) => {
    const reminders = getUserReminders(userId);
    const now = Date.now();
    
    return reminders.filter(r => {
      if (r.completed) return false;
      if (r.snoozedUntil && r.snoozedUntil > now) return false;
      return new Date(r.scheduledFor) >= new Date(now - 24 * 60 * 60 * 1000);
    });
  };
  
  const getDueReminders = () => {
    const reminders = getReminders();
    const now = Date.now();
    
    return reminders.filter(r => {
      if (r.completed) return false;
      if (r.notificationSent) return false;
      if (r.snoozedUntil && r.snoozedUntil > now) return false;
      return new Date(r.scheduledFor) <= new Date(now);
    });
  };
  
  const completeReminder = (reminderId) => {
    const reminders = getReminders();
    const index = reminders.findIndex(r => r.id === reminderId);
    
    if (index === -1) return null;
    
    reminders[index] = {
      ...reminders[index],
      completed: true,
      completedAt: Date.now()
    };
    
    saveReminders(reminders);
    
    // Create next reminder if repeating
    if (reminders[index].repeat !== 'none') {
      createNextReminder(reminders[index]);
    }
    
    return reminders[index];
  };
  
  const snoozeReminder = (reminderId, minutes = 10) => {
    const reminders = getReminders();
    const index = reminders.findIndex(r => r.id === reminderId);
    
    if (index === -1) return null;
    
    reminders[index].snoozedUntil = Date.now() + minutes * 60 * 1000;
    reminders[index].notificationSent = false;
    
    saveReminders(reminders);
    return reminders[index];
  };
  
  const createNextReminder = (reminder) => {
    const nextDate = new Date(reminder.scheduledFor);
    
    switch (reminder.repeat) {
      case 'daily':
        nextDate.setDate(nextDate.getDate() + 1);
        break;
      case 'weekly':
        nextDate.setDate(nextDate.getDate() + 7);
        break;
      case 'monthly':
        nextDate.setMonth(nextDate.getMonth() + 1);
        break;
      case 'custom':
        if (reminder.repeatInterval) {
          nextDate.setDate(nextDate.getDate() + reminder.repeatInterval);
        }
        break;
    }
    
    createReminder({
      ...reminder,
      scheduledFor: nextDate.toISOString(),
      notificationSent: false
    });
  };
  
  const deleteReminder = (reminderId) => {
    const reminders = getReminders();
    const filtered = reminders.filter(r => r.id !== reminderId);
    saveReminders(filtered);
  };
  
  const createMedicationReminder = (userId, medication, schedule) => {
    return createReminder({
      type: 'medication',
      title: `تذكير: ${medication.name}`,
      description: medication.description || '',
      userId,
      scheduledFor: schedule.time,
      repeat: schedule.repeat || 'daily',
      repeatInterval: schedule.interval || null,
      medications: [medication]
    });
  };
  
  const createAppointmentReminder = (userId, appointmentDetails) => {
    const appointmentDate = new Date(appointmentDetails.date);
    const reminderTime = new Date(appointmentDate.getTime() - (appointmentDetails.reminderMinutes || 30) * 60 * 1000);
    
    return createReminder({
      type: 'appointment',
      title: `موعد: ${appointmentDetails.title}`,
      description: appointmentDetails.description || '',
      userId,
      scheduledFor: reminderTime.toISOString(),
      repeat: 'none'
    });
  };
  
  const createFollowUpReminder = (userId, followUpDetails) => {
    return createReminder({
      type: 'followup',
      title: `متابعة: ${followUpDetails.title}`,
      description: followUpDetails.description || '',
      userId,
      scheduledFor: followUpDetails.date,
      repeat: 'none'
    });
  };
  
  const checkReminders = () => {
    const dueReminders = getDueReminders();
    
    dueReminders.forEach(reminder => {
      window.NotificationSystem.add({
        type: 'reminder',
        title: `⏰ ${reminder.title}`,
        message: reminder.description || 'لديك تذكير',
        userId: reminder.userId,
        priority: 'high',
        link: null
      });
      
      // Mark as sent
      const reminders = getReminders();
      const index = reminders.findIndex(r => r.id === reminder.id);
      if (index !== -1) {
        reminders[index].notificationSent = true;
        saveReminders(reminders);
      }
    });
  };
  
  const renderReminderList = (container, userId) => {
    container.innerHTML = '';
    
    const reminders = getActiveReminders(userId);
    
    if (reminders.length === 0) {
      container.innerHTML = '<div class="no-reminders">لا توجد تذكيرات نشطة</div>';
      return;
    }
    
    const list = document.createElement('div');
    list.className = 'reminder-list';
    
    reminders.sort((a, b) => new Date(a.scheduledFor) - new Date(b.scheduledFor));
    
    reminders.forEach(reminder => {
      const item = document.createElement('div');
      item.className = 'reminder-item';
      
      const date = new Date(reminder.scheduledFor);
      const dateStr = date.toLocaleDateString('ar-IQ', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
      
      const typeIcons = {
        medication: '💊',
        appointment: '📅',
        followup: '🔄',
        custom: '🔔'
      };
      
      const typeLabels = {
        medication: 'دواء',
        appointment: 'موعد',
        followup: 'متابعة',
        custom: 'تذكير'
      };
      
      item.innerHTML = `
        <div class="reminder-icon">${typeIcons[reminder.type] || '🔔'}</div>
        <div class="reminder-content">
          <div class="reminder-title">${reminder.title}</div>
          <div class="reminder-type">${typeLabels[reminder.type] || 'تذكير'}</div>
          <div class="reminder-time">${dateStr}</div>
          ${reminder.description ? `<div class="reminder-description">${reminder.description}</div>` : ''}
          ${reminder.repeat !== 'none' ? `<div class="reminder-repeat">⟳ ${reminder.repeat}</div>` : ''}
        </div>
        <div class="reminder-actions">
          <button class="reminder-btn complete" title="إكمال">✓</button>
          <button class="reminder-btn snooze" title="تأجيل 10 دقائق">💤</button>
          <button class="reminder-btn delete" title="حذف">🗑️</button>
        </div>
      `;
      
      item.querySelector('.complete').onclick = () => {
        completeReminder(reminder.id);
        renderReminderList(container, userId);
      };
      
      item.querySelector('.snooze').onclick = () => {
        snoozeReminder(reminder.id, 10);
        renderReminderList(container, userId);
      };
      
      item.querySelector('.delete').onclick = () => {
        if (confirm('هل تريد حذف هذا التذكير؟')) {
          deleteReminder(reminder.id);
          renderReminderList(container, userId);
        }
      };
      
      list.appendChild(item);
    });
    
    container.appendChild(list);
  };
  
  const renderReminderForm = (container, userId, onSubmit) => {
    container.innerHTML = '';
    
    const form = document.createElement('div');
    form.className = 'reminder-form';
    
    form.innerHTML = `
      <div class="form-group">
        <label>نوع التذكير</label>
        <select class="reminder-type">
          <option value="medication">دواء</option>
          <option value="appointment">موعد</option>
          <option value="followup">متابعة</option>
          <option value="custom">تذكير مخصص</option>
        </select>
      </div>
      <div class="form-group">
        <label>العنوان</label>
        <input type="text" class="reminder-title" placeholder="عنوان التذكير" />
      </div>
      <div class="form-group">
        <label>الوصف</label>
        <textarea class="reminder-description" placeholder="وصف التذكير (اختياري)"></textarea>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>التاريخ</label>
          <input type="date" class="reminder-date" />
        </div>
        <div class="form-group">
          <label>الوقت</label>
          <input type="time" class="reminder-time" />
        </div>
      </div>
      <div class="form-group">
        <label>التكرار</label>
        <select class="reminder-repeat">
          <option value="none">بدون تكرار</option>
          <option value="daily">يومياً</option>
          <option value="weekly">أسبوعياً</option>
          <option value="monthly">شهرياً</option>
          <option value="custom">مخصص</option>
        </select>
      </div>
      <div class="form-group custom-interval" style="display:none;">
        <label>فاصل التكرار (أيام)</label>
        <input type="number" class="reminder-interval" min="1" value="1" />
      </div>
      <button class="btn primary create-reminder">إنشاء التذكير</button>
    `;
    
    const typeSelect = form.querySelector('.reminder-type');
    const repeatSelect = form.querySelector('.reminder-repeat');
    const intervalGroup = form.querySelector('.custom-interval');
    
    repeatSelect.onchange = () => {
      intervalGroup.style.display = repeatSelect.value === 'custom' ? 'block' : 'none';
    };
    
    form.querySelector('.create-reminder').onclick = () => {
      const date = form.querySelector('.reminder-date').value;
      const time = form.querySelector('.reminder-time').value;
      
      if (!date || !time) {
        alert('يرجى تحديد التاريخ والوقت');
        return;
      }
      
      const scheduledFor = new Date(`${date}T${time}`);
      
      const reminder = createReminder({
        type: typeSelect.value,
        title: form.querySelector('.reminder-title').value,
        description: form.querySelector('.reminder-description').value,
        userId,
        scheduledFor: scheduledFor.toISOString(),
        repeat: repeatSelect.value,
        repeatInterval: repeatSelect.value === 'custom' 
          ? parseInt(form.querySelector('.reminder-interval').value) 
          : null
      });
      
      if (onSubmit) onSubmit(reminder);
    };
    
    container.appendChild(form);
  };
  
  // Check reminders every minute
  setInterval(checkReminders, 60000);
  
  return {
    create: createReminder,
    getUserReminders,
    getActiveReminders,
    getDueReminders,
    complete: completeReminder,
    snooze: snoozeReminder,
    delete: deleteReminder,
    createMedicationReminder,
    createAppointmentReminder,
    createFollowUpReminder,
    renderList: renderReminderList,
    renderForm: renderReminderForm,
    check: checkReminders
  };
})();
