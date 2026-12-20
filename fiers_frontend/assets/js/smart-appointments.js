window.SmartAppointments = (function(){
  const STORAGE_KEY = 'appointments';
  
  const createAppointment = (appointment) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    
    const newAppointment = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: appointment.patientId,
      staffPin: appointment.staffPin,
      staffName: appointment.staffName || '',
      facility: appointment.facility || '',
      date: appointment.date,
      time: appointment.time,
      duration: appointment.duration || 30,
      type: appointment.type || 'general',
      status: 'scheduled',
      notes: appointment.notes || '',
      reminderSent: false,
      createdAt: Date.now(),
      updatedAt: Date.now()
    };
    
    appointments.push(newAppointment);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(appointments));
    
    window.NotificationSystem.createAppointmentReminder(
      appointment.patientId,
      appointment.staffName,
      appointment.date
    );
    
    return newAppointment;
  };
  
  const getPatientAppointments = (patientId) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    return appointments
      .filter(a => a.patientId === patientId)
      .sort((a, b) => new Date(a.date) - new Date(b.date));
  };
  
  const getStaffAppointments = (staffPin) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    return appointments
      .filter(a => a.staffPin === staffPin)
      .sort((a, b) => new Date(a.date) - new Date(b.date));
  };
  
  const getAvailableSlots = (staffPin, date) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const staffAppointments = appointments.filter(a => 
      a.staffPin === staffPin && 
      a.date === date && 
      a.status !== 'cancelled'
    );
    
    const bookedTimes = staffAppointments.map(a => a.time);
    const allSlots = [];
    
    for (let hour = 8; hour < 17; hour++) {
      for (let min = 0; min < 60; min += 30) {
        const time = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`;
        if (!bookedTimes.includes(time)) {
          allSlots.push(time);
        }
      }
    }
    
    return allSlots;
  };
  
  const suggestBestTimes = (staffPin, preferredDate, preferredTime) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const staffAppointments = appointments.filter(a => a.staffPin === staffPin);
    
    const suggestions = [];
    
    for (let day = 0; day < 7; day++) {
      const date = new Date(preferredDate);
      date.setDate(date.getDate() + day);
      const dateStr = date.toISOString().split('T')[0];
      
      const dayAppointments = staffAppointments.filter(a => a.date === dateStr);
      const bookedTimes = dayAppointments.map(a => a.time);
      
      let availableCount = 0;
      for (let hour = 8; hour < 17; hour++) {
        for (let min = 0; min < 60; min += 30) {
          const time = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`;
          if (!bookedTimes.includes(time)) {
            availableCount++;
          }
        }
      }
      
      suggestions.push({
        date: dateStr,
        dayName: date.toLocaleDateString('ar-IQ', { weekday: 'long' }),
        availableSlots: availableCount,
        score: day === 0 ? 10 : 10 - day
      });
    }
    
    return suggestions.sort((a, b) => b.score - a.score || b.availableSlots - a.availableSlots);
  };
  
  const updateAppointment = (appointmentId, updates) => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const index = appointments.findIndex(a => a.id === appointmentId);
    
    if (index === -1) return null;
    
    appointments[index] = {
      ...appointments[index],
      ...updates,
      updatedAt: Date.now()
    };
    
    localStorage.setItem(STORAGE_KEY, JSON.stringify(appointments));
    return appointments[index];
  };
  
  const cancelAppointment = (appointmentId, reason = '') => {
    return updateAppointment(appointmentId, {
      status: 'cancelled',
      cancellationReason: reason,
      cancelledAt: Date.now()
    });
  };
  
  const checkReminders = () => {
    const appointments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const now = new Date();
    
    appointments.forEach(appointment => {
      if (appointment.status === 'scheduled' && !appointment.reminderSent) {
        const appointmentDate = new Date(appointment.date);
        const diffDays = Math.ceil((appointmentDate - now) / (1000 * 60 * 60 * 24));
        
        if (diffDays <= 1 && diffDays >= 0) {
          window.NotificationSystem.createAppointmentReminder(
            appointment.patientId,
            appointment.staffName,
            appointment.date
          );
          
          updateAppointment(appointment.id, { reminderSent: true });
        }
      }
    });
  };
  
  const renderAppointmentScheduler = (container, staffPin, staffName, patientId, onBook) => {
    container.innerHTML = '';
    
    const scheduler = document.createElement('div');
    scheduler.className = 'appointment-scheduler';
    
    scheduler.innerHTML = `
      <div class="scheduler-header">
        <h3>حجز موعد مع ${staffName}</h3>
      </div>
      <div class="scheduler-body">
        <div class="form-group">
          <label>التاريخ</label>
          <input type="date" class="appointment-date" min="${new Date().toISOString().split('T')[0]}" />
        </div>
        <div class="form-group">
          <label>الوقت المفضل</label>
          <select class="appointment-time">
            <option value="">اختر الوقت</option>
          </select>
        </div>
        <div class="form-group">
          <label>نوع الموعد</label>
          <select class="appointment-type">
            <option value="general">كشف عام</option>
            <option value="followup">متابعة</option>
            <option value="emergency">طوارئ</option>
            <option value="consultation">استشارة</option>
          </select>
        </div>
        <div class="form-group">
          <label>ملاحظات</label>
          <textarea class="appointment-notes" placeholder="أضف أي ملاحظات (اختياري)"></textarea>
        </div>
        <div class="suggestions-container"></div>
        <button class="book-appointment-btn btn primary">حجز الموعد</button>
      </div>
    `;
    
    const dateInput = scheduler.querySelector('.appointment-date');
    const timeSelect = scheduler.querySelector('.appointment-time');
    const typeSelect = scheduler.querySelector('.appointment-type');
    const notesInput = scheduler.querySelector('.appointment-notes');
    const suggestionsContainer = scheduler.querySelector('.suggestions-container');
    const bookBtn = scheduler.querySelector('.book-appointment-btn');
    
    dateInput.onchange = () => {
      const date = dateInput.value;
      if (date) {
        const slots = getAvailableSlots(staffPin, date);
        timeSelect.innerHTML = '<option value="">اختر الوقت</option>';
        slots.forEach(slot => {
          const option = document.createElement('option');
          option.value = slot;
          option.textContent = slot;
          timeSelect.appendChild(option);
        });
        
        const suggestions = suggestBestTimes(staffPin, date, '');
        renderSuggestions(suggestionsContainer, suggestions);
      }
    };
    
    bookBtn.onclick = () => {
      const appointment = createAppointment({
        patientId,
        staffPin,
        staffName,
        date: dateInput.value,
        time: timeSelect.value,
        type: typeSelect.value,
        notes: notesInput.value
      });
      
      onBook(appointment);
    };
    
    container.appendChild(scheduler);
  };
  
  const renderSuggestions = (container, suggestions) => {
    container.innerHTML = '';
    
    if (!suggestions || suggestions.length === 0) return;
    
    const title = document.createElement('div');
    title.className = 'suggestions-title';
    title.textContent = 'الأوقات المقترحة:';
    container.appendChild(title);
    
    const list = document.createElement('div');
    list.className = 'suggestions-list';
    
    suggestions.slice(0, 3).forEach(suggestion => {
      const item = document.createElement('div');
      item.className = 'suggestion-item';
      item.innerHTML = `
        <div class="suggestion-day">${suggestion.dayName}</div>
        <div class="suggestion-date">${suggestion.date}</div>
        <div class="suggestion-slots">${suggestion.availableSlots} موعد متاح</div>
      `;
      list.appendChild(item);
    });
    
    container.appendChild(list);
  };
  
  const renderAppointmentList = (container, appointments) => {
    container.innerHTML = '';
    
    if (!appointments || appointments.length === 0) {
      container.innerHTML = '<div class="no-appointments">لا توجد مواعيد</div>';
      return;
    }
    
    appointments.forEach(appointment => {
      const card = document.createElement('div');
      card.className = 'appointment-card';
      
      const date = new Date(appointment.date).toLocaleDateString('ar-IQ', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      });
      
      const statusColors = {
        scheduled: 'var(--green)',
        completed: 'var(--blue)',
        cancelled: 'var(--orange)',
        'no-show': 'var(--orange)'
      };
      
      const statusLabels = {
        scheduled: 'مجدول',
        completed: 'مكتمل',
        cancelled: 'ملغي',
        'no-show': 'لم يحضر'
      };
      
      card.innerHTML = `
        <div class="appointment-header">
          <div class="appointment-date">${date}</div>
          <div class="appointment-time">${appointment.time}</div>
        </div>
        <div class="appointment-body">
          <div class="appointment-staff">${appointment.staffName}</div>
          <div class="appointment-type">${appointment.type}</div>
        </div>
        <div class="appointment-footer">
          <div class="appointment-status" style="color: ${statusColors[appointment.status]}">
            ${statusLabels[appointment.status]}
          </div>
        </div>
      `;
      
      container.appendChild(card);
    });
  };
  
  setInterval(checkReminders, 60000);
  
  return {
    create: createAppointment,
    getPatientAppointments,
    getStaffAppointments,
    getAvailableSlots,
    suggestBestTimes,
    update: updateAppointment,
    cancel: cancelAppointment,
    renderScheduler: renderAppointmentScheduler,
    renderList: renderAppointmentList
  };
})();
