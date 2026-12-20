window.EmergencySystem = (function(){
  const STORAGE_KEY = 'emergencies';
  
  const getEmergencies = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveEmergencies = (emergencies) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(emergencies));
  };
  
  const createEmergency = (emergency) => {
    const emergencies = getEmergencies();
    
    const newEmergency = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: emergency.patientId,
      patientName: emergency.patientName || '',
      patientPhone: emergency.patientPhone || '',
      type: emergency.type || 'general',
      severity: emergency.severity || 'moderate',
      chiefComplaint: emergency.chiefComplaint || '',
      symptoms: emergency.symptoms || [],
      vitalSigns: emergency.vitalSigns || {},
      location: emergency.location || '',
      reportedBy: emergency.reportedBy || '',
      reportedAt: Date.now(),
      status: 'active',
      assignedTo: emergency.assignedTo || null,
      assignedAt: null,
      triageLevel: calculateTriageLevel(emergency),
      notes: emergency.notes || '',
      actions: [],
      resolvedAt: null,
      resolvedBy: null,
      outcome: null
    };
    
    emergencies.push(newEmergency);
    saveEmergencies(emergencies);
    
    // Notify all relevant staff
    window.NotificationSystem.add({
      type: 'emergency',
      title: '🚨 حالة طوارئ',
      message: `${newEmergency.patientName} - ${newEmergency.chiefComplaint}`,
      priority: 'high',
      link: null
    });
    
    return newEmergency;
  };
  
  const calculateTriageLevel = (emergency) => {
    const severityScores = {
      critical: 4,
      severe: 3,
      moderate: 2,
      mild: 1
    };
    
    const symptoms = emergency.symptoms || [];
    const criticalSymptoms = ['صعوبة تنفس', 'ألم صدر', 'فقدان وعي', 'نزيف شديد', 'تسمم'];
    const severeSymptoms = ['حمى عالية', 'ألم شديد', 'جفاف', 'صدمة'];
    
    let score = severityScores[emergency.severity] || 2;
    
    symptoms.forEach(symptom => {
      if (criticalSymptoms.includes(symptom)) score = Math.max(score, 4);
      if (severeSymptoms.includes(symptom)) score = Math.max(score, 3);
    });
    
    if (score >= 4) return 'red';
    if (score >= 3) return 'orange';
    if (score >= 2) return 'yellow';
    return 'green';
  };
  
  const getActiveEmergencies = () => {
    const emergencies = getEmergencies();
    return emergencies.filter(e => e.status === 'active')
      .sort((a, b) => {
        const triageOrder = { red: 0, orange: 1, yellow: 2, green: 3 };
        return triageOrder[a.triageLevel] - triageOrder[b.triageLevel] || a.reportedAt - b.reportedAt;
      });
  };
  
  const getPatientEmergencies = (patientId) => {
    const emergencies = getEmergencies();
    return emergencies.filter(e => e.patientId === patientId)
      .sort((a, b) => b.reportedAt - a.reportedAt);
  };
  
  const getEmergencyById = (emergencyId) => {
    const emergencies = getEmergencies();
    return emergencies.find(e => e.id === emergencyId) || null;
  };
  
  const assignEmergency = (emergencyId, staffId, staffName) => {
    const emergencies = getEmergencies();
    const index = emergencies.findIndex(e => e.id === emergencyId);
    
    if (index === -1) return null;
    
    emergencies[index] = {
      ...emergencies[index],
      assignedTo: staffId,
      assignedAt: Date.now(),
      actions: [
        ...emergencies[index].actions,
        {
          type: 'assignment',
          staffId,
          staffName,
          timestamp: Date.now(),
          note: 'تم تعيين الحالة'
        }
      ]
    };
    
    saveEmergencies(emergencies);
    
    // Notify assigned staff
    window.NotificationSystem.add({
      type: 'emergency',
      title: '🚨 تعيين حالة طوارئ',
      message: `تم تعيين حالة طوارئ إليك`,
      userId: staffId,
      priority: 'high',
      link: null
    });
    
    return emergencies[index];
  };
  
  const addEmergencyAction = (emergencyId, action) => {
    const emergencies = getEmergencies();
    const index = emergencies.findIndex(e => e.id === emergencyId);
    
    if (index === -1) return null;
    
    emergencies[index].actions.push({
      ...action,
      timestamp: Date.now()
    });
    
    saveEmergencies(emergencies);
    return emergencies[index];
  };
  
  const updateVitalSigns = (emergencyId, vitalSigns) => {
    const emergencies = getEmergencies();
    const index = emergencies.findIndex(e => e.id === emergencyId);
    
    if (index === -1) return null;
    
    emergencies[index].vitalSigns = {
      ...emergencies[index].vitalSigns,
      ...vitalSigns,
      lastUpdated: Date.now()
    };
    
    // Re-calculate triage level based on vital signs
    emergencies[index].triageLevel = calculateTriageLevel({
      ...emergencies[index],
      severity: determineSeverityFromVitals(vitalSigns)
    });
    
    saveEmergencies(emergencies);
    return emergencies[index];
  };
  
  const determineSeverityFromVitals = (vitalSigns) => {
    if (!vitalSigns) return 'moderate';
    
    const { bloodPressure, heartRate, oxygenSaturation, temperature } = vitalSigns;
    
    if (bloodPressure) {
      const bp = bloodPressure.split('/');
      if (bp.length === 2) {
        const systolic = parseInt(bp[0]);
        const diastolic = parseInt(bp[1]);
        if (systolic > 180 || systolic < 90 || diastolic > 120 || diastolic < 60) {
          return 'critical';
        }
      }
    }
    
    if (heartRate && (heartRate > 120 || heartRate < 50)) {
      return 'critical';
    }
    
    if (oxygenSaturation && oxygenSaturation < 90) {
      return 'critical';
    }
    
    if (temperature && temperature > 40) {
      return 'severe';
    }
    
    return 'moderate';
  };
  
  const resolveEmergency = (emergencyId, outcome, resolvedBy, notes = '') => {
    const emergencies = getEmergencies();
    const index = emergencies.findIndex(e => e.id === emergencyId);
    
    if (index === -1) return null;
    
    emergencies[index] = {
      ...emergencies[index],
      status: 'resolved',
      resolvedAt: Date.now(),
      resolvedBy,
      outcome,
      notes: notes || emergencies[index].notes,
      actions: [
        ...emergencies[index].actions,
        {
          type: 'resolution',
          staffId: resolvedBy,
          timestamp: Date.now(),
          note: `تم حل الحالة: ${outcome}`
        }
      ]
    };
    
    saveEmergencies(emergencies);
    
    return emergencies[index];
  };
  
  const getEmergencyStats = () => {
    const emergencies = getEmergencies();
    const active = emergencies.filter(e => e.status === 'active');
    const resolved = emergencies.filter(e => e.status === 'resolved');
    
    const triageCounts = {
      red: active.filter(e => e.triageLevel === 'red').length,
      orange: active.filter(e => e.triageLevel === 'orange').length,
      yellow: active.filter(e => e.triageLevel === 'yellow').length,
      green: active.filter(e => e.triageLevel === 'green').length
    };
    
    const severityCounts = {
      critical: active.filter(e => e.severity === 'critical').length,
      severe: active.filter(e => e.severity === 'severe').length,
      moderate: active.filter(e => e.severity === 'moderate').length,
      mild: active.filter(e => e.severity === 'mild').length
    };
    
    const avgResponseTime = resolved.length > 0
      ? resolved.reduce((sum, e) => {
          const responseTime = e.assignedAt ? e.assignedAt - e.reportedAt : 0;
          return sum + responseTime;
        }, 0) / resolved.length
      : 0;
    
    return {
      total: emergencies.length,
      active: active.length,
      resolved: resolved.length,
      triageCounts,
      severityCounts,
      avgResponseTime
    };
  };
  
  const renderEmergencyForm = (container, onSubmit) => {
    container.innerHTML = '';
    
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    
    const form = document.createElement('div');
    form.className = 'emergency-form';
    
    form.innerHTML = `
      <div class="emergency-header">
        <h2>🚨 الإبلاغ عن حالة طوارئ</h2>
      </div>
      <div class="form-group">
        <label>المريض *</label>
        <select class="emergency-patient">
          <option value="">اختر المريض</option>
          ${patients.map(p => `<option value="${p.id}" data-name="${p.name}" data-phone="${p.phone || ''}">${p.name}</option>`).join('')}
        </select>
      </div>
      <div class="form-group">
        <label>رقم الهاتف</label>
        <input type="tel" class="emergency-phone" placeholder="رقم الهاتف" />
      </div>
      <div class="form-group">
        <label>نوع الحالة *</label>
        <select class="emergency-type">
          <option value="general">عام</option>
          <option value="trauma">إصابة/رضح</option>
          <option value="cardiac">قلب</option>
          <option value="respiratory">تنفس</option>
          <option value="neurological">عصبي</option>
          <option value="poisoning">تسمم</option>
          <option value="burns">حروق</option>
          <option value="other">أخرى</option>
        </select>
      </div>
      <div class="form-group">
        <label>الشكوى الرئيسية *</label>
        <textarea class="emergency-complaint" placeholder="وصف الحالة..." rows="3"></textarea>
      </div>
      <div class="form-group">
        <label>الأعراض</label>
        <div class="symptoms-list">
          <label><input type="checkbox" value="صعوبة تنفس" /> صعوبة تنفس</label>
          <label><input type="checkbox" value="ألم صدر" /> ألم صدر</label>
          <label><input type="checkbox" value="فقدان وعي" /> فقدان وعي</label>
          <label><input type="checkbox" value="نزيف" /> نزيف</label>
          <label><input type="checkbox" value="دوخة" /> دوخة</label>
          <label><input type="checkbox" value="قيء" /> قيء</label>
          <label><input type="checkbox" value="حمى" /> حمى</label>
          <label><input type="checkbox" value="ألم شديد" /> ألم شديد</label>
        </div>
      </div>
      <div class="form-group">
        <label>العلامات الحيوية</label>
        <div class="vitals-grid">
          <input type="text" class="vital-bp" placeholder="ضغط الدم (120/80)" />
          <input type="number" class="vital-hr" placeholder="النبض" />
          <input type="number" class="vital-o2" placeholder="الأكسجين %" />
          <input type="number" class="vital-temp" placeholder="الحرارة °C" />
        </div>
      </div>
      <div class="form-group">
        <label>الموقع</label>
        <input type="text" class="emergency-location" placeholder="الموقع الحالي" />
      </div>
      <div class="form-group">
        <label>درجة الخطورة *</label>
        <select class="emergency-severity">
          <option value="mild">خفيفة</option>
          <option value="moderate">متوسطة</option>
          <option value="severe">شديدة</option>
          <option value="critical">حرجة</option>
        </select>
      </div>
      <div class="form-group">
        <label>ملاحظات إضافية</label>
        <textarea class="emergency-notes" placeholder="أي معلومات إضافية..." rows="2"></textarea>
      </div>
      <button class="btn emergency-submit">🚨 إرسال حالة الطوارئ</button>
    `;
    
    const patientSelect = form.querySelector('.emergency-patient');
    
    patientSelect.onchange = () => {
      const selectedOption = patientSelect.options[patientSelect.selectedIndex];
      form.querySelector('.emergency-phone').value = selectedOption.dataset.phone || '';
    };
    
    form.querySelector('.emergency-submit').onclick = () => {
      const patientId = form.querySelector('.emergency-patient').value;
      const selectedOption = patientSelect.options[patientSelect.selectedIndex];
      
      if (!patientId) {
        alert('يرجى اختيار المريض');
        return;
      }
      
      const symptoms = [];
      form.querySelectorAll('.symptoms-list input:checked').forEach(cb => {
        symptoms.push(cb.value);
      });
      
      const vitalSigns = {};
      const bp = form.querySelector('.vital-bp').value;
      if (bp) vitalSigns.bloodPressure = bp;
      const hr = form.querySelector('.vital-hr').value;
      if (hr) vitalSigns.heartRate = parseInt(hr);
      const o2 = form.querySelector('.vital-o2').value;
      if (o2) vitalSigns.oxygenSaturation = parseInt(o2);
      const temp = form.querySelector('.vital-temp').value;
      if (temp) vitalSigns.temperature = parseFloat(temp);
      
      const emergency = createEmergency({
        patientId,
        patientName: selectedOption.dataset.name,
        patientPhone: form.querySelector('.emergency-phone').value,
        type: form.querySelector('.emergency-type').value,
        severity: form.querySelector('.emergency-severity').value,
        chiefComplaint: form.querySelector('.emergency-complaint').value,
        symptoms,
        vitalSigns,
        location: form.querySelector('.emergency-location').value,
        notes: form.querySelector('.emergency-notes').value
      });
      
      if (onSubmit) onSubmit(emergency);
    };
    
    container.appendChild(form);
  };
  
  const renderEmergencyCard = (container, emergency, onAction = null) => {
    container.innerHTML = '';
    
    const card = document.createElement('div');
    card.className = `emergency-card triage-${emergency.triageLevel}`;
    
    const time = new Date(emergency.reportedAt).toLocaleTimeString('ar-IQ', {
      hour: '2-digit',
      minute: '2-digit'
    });
    
    const triageLabels = {
      red: 'أحمر - حرج',
      orange: 'برتقالي - شديد',
      yellow: 'أصفر - متوسط',
      green: 'أخضر - خفيف'
    };
    
    card.innerHTML = `
      <div class="emergency-header">
        <div class="emergency-priority triage-${emergency.triageLevel}">
          ${triageLabels[emergency.triageLevel]}
        </div>
        <div class="emergency-time">${time}</div>
        <div class="emergency-id">#${emergency.id.slice(-6)}</div>
      </div>
      <div class="emergency-body">
        <div class="emergency-patient">
          <strong>المريض:</strong> ${emergency.patientName}
        </div>
        <div class="emergency-complaint">
          <strong>الشكوى:</strong> ${emergency.chiefComplaint}
        </div>
        ${emergency.symptoms.length ? `
          <div class="emergency-symptoms">
            <strong>الأعراض:</strong> ${emergency.symptoms.join(', ')}
          </div>
        ` : ''}
        ${Object.keys(emergency.vitalSigns).length ? `
          <div class="emergency-vitals">
            <strong>العلامات الحيوية:</strong>
            <div class="vitals-display">
              ${emergency.vitalSigns.bloodPressure ? `<span>ضغط: ${emergency.vitalSigns.bloodPressure}</span>` : ''}
              ${emergency.vitalSigns.heartRate ? `<span>نبض: ${emergency.vitalSigns.heartRate}</span>` : ''}
              ${emergency.vitalSigns.oxygenSaturation ? `<span>أكسجين: ${emergency.vitalSigns.oxygenSaturation}%</span>` : ''}
              ${emergency.vitalSigns.temperature ? `<span>حرارة: ${emergency.vitalSigns.temperature}°C</span>` : ''}
            </div>
          </div>
        ` : ''}
        ${emergency.location ? `<div class="emergency-location"><strong>الموقع:</strong> ${emergency.location}</div>` : ''}
      </div>
      <div class="emergency-actions">
        ${!emergency.assignedTo ? `
          <button class="btn primary assign-emergency">تعيين</button>
        ` : `
          <button class="btn info update-vitals">تحديث العلامات</button>
          <button class="btn primary resolve-emergency">حل الحالة</button>
        `}
      </div>
    `;
    
    if (!emergency.assignedTo) {
      card.querySelector('.assign-emergency').onclick = () => {
        if (onAction) onAction('assign', emergency.id);
      };
    } else {
      card.querySelector('.update-vitals').onclick = () => {
        if (onAction) onAction('update-vitals', emergency.id);
      };
      
      card.querySelector('.resolve-emergency').onclick = () => {
        const outcome = prompt('نتيجة الحالة:');
        if (outcome) {
          if (onAction) onAction('resolve', emergency.id, outcome);
        }
      };
    }
    
    container.appendChild(card);
  };
  
  const renderEmergencyBoard = (container) => {
    container.innerHTML = '';
    
    const stats = getEmergencyStats();
    const activeEmergencies = getActiveEmergencies();
    
    const board = document.createElement('div');
    board.className = 'emergency-board';
    
    board.innerHTML = `
      <div class="emergency-stats">
        <div class="stat-card urgent">
          <div class="stat-value">${stats.triageCounts.red}</div>
          <div class="stat-label">أحمر</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-value">${stats.triageCounts.orange}</div>
          <div class="stat-label">برتقالي</div>
        </div>
        <div class="stat-card info">
          <div class="stat-value">${stats.triageCounts.yellow}</div>
          <div class="stat-label">أصفر</div>
        </div>
        <div class="stat-card success">
          <div class="stat-value">${stats.triageCounts.green}</div>
          <div class="stat-label">أخضر</div>
        </div>
      </div>
      <div class="emergency-list">
        ${activeEmergencies.length === 0 ? '<div class="no-emergencies">لا توجد حالات طوارئ نشطة</div>' : ''}
      </div>
    `;
    
    const listContainer = board.querySelector('.emergency-list');
    
    activeEmergencies.forEach(emergency => {
      const item = document.createElement('div');
      item.className = 'emergency-list-item';
      
      const time = new Date(emergency.reportedAt).toLocaleTimeString('ar-IQ', {
        hour: '2-digit',
        minute: '2-digit'
      });
      
      item.innerHTML = `
        <div class="item-priority triage-${emergency.triageLevel}"></div>
        <div class="item-content">
          <div class="item-patient">${emergency.patientName}</div>
          <div class="item-complaint">${emergency.chiefComplaint}</div>
        </div>
        <div class="item-time">${time}</div>
      `;
      
      item.onclick = () => {
        window.EmergencySystem.renderCard(container, emergency, (action, id, data) => {
          // Handle actions
        });
      };
      
      listContainer.appendChild(item);
    });
    
    container.appendChild(board);
  };
  
  return {
    create: createEmergency,
    getActiveEmergencies,
    getPatientEmergencies,
    getEmergencyById,
    assign: assignEmergency,
    addAction: addEmergencyAction,
    updateVitalSigns,
    resolve: resolveEmergency,
    getStats: getEmergencyStats,
    renderForm: renderEmergencyForm,
    renderCard: renderEmergencyCard,
    renderBoard: renderEmergencyBoard
  };
})();
