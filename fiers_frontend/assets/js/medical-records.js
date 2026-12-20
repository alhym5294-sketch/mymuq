window.MedicalRecords = (function(){
  const addMedicalRecord = (patientId, record) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patientIndex = patients.findIndex(p => p.id === patientId);
    
    if (patientIndex === -1) return null;
    
    if (!Array.isArray(patients[patientIndex].medicalRecords)) {
      patients[patientIndex].medicalRecords = [];
    }
    
    const newRecord = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      date: record.date || Date.now(),
      type: record.type || 'general',
      chiefComplaint: record.chiefComplaint || '',
      diagnosis: record.diagnosis || '',
      treatment: record.treatment || '',
      medications: record.medications || [],
      labResults: record.labResults || [],
      radiologyResults: record.radiologyResults || [],
      vitalSigns: record.vitalSigns || {},
      notes: record.notes || '',
      doctorId: record.doctorId || null,
      doctorName: record.doctorName || '',
      facility: record.facility || '',
      followUpDate: record.followUpDate || null,
      attachments: record.attachments || [],
      tags: record.tags || []
    };
    
    patients[patientIndex].medicalRecords.push(newRecord);
    localStorage.setItem('patients', JSON.stringify(patients));
    
    return newRecord;
  };
  
  const getPatientRecords = (patientId, filters = {}) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patient = patients.find(p => p.id === patientId);
    
    if (!patient || !patient.medicalRecords) return [];
    
    let records = patient.medicalRecords;
    
    if (filters.type) {
      records = records.filter(r => r.type === filters.type);
    }
    
    if (filters.startDate) {
      records = records.filter(r => new Date(r.date) >= new Date(filters.startDate));
    }
    
    if (filters.endDate) {
      records = records.filter(r => new Date(r.date) <= new Date(filters.endDate));
    }
    
    if (filters.doctorId) {
      records = records.filter(r => r.doctorId === filters.doctorId);
    }
    
    return records.sort((a, b) => new Date(b.date) - new Date(a.date));
  };
  
  const updateMedicalRecord = (patientId, recordId, updates) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patientIndex = patients.findIndex(p => p.id === patientId);
    
    if (patientIndex === -1) return null;
    
    const recordIndex = patients[patientIndex].medicalRecords.findIndex(r => r.id === recordId);
    if (recordIndex === -1) return null;
    
    patients[patientIndex].medicalRecords[recordIndex] = {
      ...patients[patientIndex].medicalRecords[recordIndex],
      ...updates,
      updatedAt: Date.now()
    };
    
    localStorage.setItem('patients', JSON.stringify(patients));
    return patients[patientIndex].medicalRecords[recordIndex];
  };
  
  const deleteMedicalRecord = (patientId, recordId) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patientIndex = patients.findIndex(p => p.id === patientId);
    
    if (patientIndex === -1) return false;
    
    patients[patientIndex].medicalRecords = patients[patientIndex].medicalRecords.filter(r => r.id !== recordId);
    localStorage.setItem('patients', JSON.stringify(patients));
    return true;
  };
  
  const addVitalSigns = (patientId, vitalSigns) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patientIndex = patients.findIndex(p => p.id === patientId);
    
    if (patientIndex === -1) return null;
    
    if (!Array.isArray(patients[patientIndex].vitalSignsHistory)) {
      patients[patientIndex].vitalSignsHistory = [];
    }
    
    const newVitals = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      date: vitalSigns.date || Date.now(),
      bloodPressure: vitalSigns.bloodPressure || '',
      heartRate: vitalSigns.heartRate || null,
      temperature: vitalSigns.temperature || null,
      weight: vitalSigns.weight || null,
      height: vitalSigns.height || null,
      oxygenSaturation: vitalSigns.oxygenSaturation || null,
      respiratoryRate: vitalSigns.respiratoryRate || null,
      bloodGlucose: vitalSigns.bloodGlucose || null,
      notes: vitalSigns.notes || ''
    };
    
    patients[patientIndex].vitalSignsHistory.push(newVitals);
    localStorage.setItem('patients', JSON.stringify(patients));
    
    return newVitals;
  };
  
  const getVitalSignsHistory = (patientId) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patient = patients.find(p => p.id === patientId);
    
    if (!patient || !patient.vitalSignsHistory) return [];
    
    return patient.vitalSignsHistory.sort((a, b) => new Date(b.date) - new Date(a.date));
  };
  
  const generateMedicalSummary = (patientId) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patient = patients.find(p => p.id === patientId);
    
    if (!patient) return null;
    
    const records = patient.medicalRecords || [];
    const vitals = patient.vitalSignsHistory || [];
    
    const diagnoses = {};
    records.forEach(r => {
      if (r.diagnosis) {
        diagnoses[r.diagnosis] = (diagnoses[r.diagnosis] || 0) + 1;
      }
    });
    
    const topDiagnoses = Object.entries(diagnoses)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);
    
    const recentRecords = records.slice(0, 5);
    const latestVitals = vitals[0] || null;
    
    return {
      patient: {
        id: patient.id,
        name: patient.name,
        age: patient.age,
        gender: patient.gender
      },
      totalRecords: records.length,
      topDiagnoses,
      recentRecords,
      latestVitals,
      generatedAt: Date.now()
    };
  };
  
  const renderMedicalRecord = (container, record) => {
    container.innerHTML = '';
    
    const card = document.createElement('div');
    card.className = 'medical-record-card';
    
    const date = new Date(record.date).toLocaleDateString('ar-IQ', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
    
    card.innerHTML = `
      <div class="record-header">
        <div class="record-date">${date}</div>
        <div class="record-type">${record.type}</div>
      </div>
      ${record.chiefComplaint ? `<div class="record-section"><strong>الشكوى الرئيسية:</strong> ${record.chiefComplaint}</div>` : ''}
      ${record.diagnosis ? `<div class="record-section"><strong>التشخيص:</strong> ${record.diagnosis}</div>` : ''}
      ${record.treatment ? `<div class="record-section"><strong>العلاج:</strong> ${record.treatment}</div>` : ''}
      ${record.medications && record.medications.length ? `
        <div class="record-section">
          <strong>الأدوية:</strong>
          <ul>${record.medications.map(m => `<li>${m}</li>`).join('')}</ul>
        </div>
      ` : ''}
      ${record.vitalSigns && Object.keys(record.vitalSigns).length ? `
        <div class="record-section">
          <strong>العلامات الحيوية:</strong>
          <div class="vital-signs-grid">
            ${record.vitalSigns.bloodPressure ? `<div>ضغط الدم: ${record.vitalSigns.bloodPressure}</div>` : ''}
            ${record.vitalSigns.heartRate ? `<div>نبض القلب: ${record.vitalSigns.heartRate} نبضة/دقيقة</div>` : ''}
            ${record.vitalSigns.temperature ? `<div>درجة الحرارة: ${record.vitalSigns.temperature}°C</div>` : ''}
            ${record.vitalSigns.weight ? `<div>الوزن: ${record.vitalSigns.weight} كغ</div>` : ''}
          </div>
        </div>
      ` : ''}
      ${record.notes ? `<div class="record-section"><strong>ملاحظات:</strong> ${record.notes}</div>` : ''}
      ${record.doctorName ? `<div class="record-footer"><strong>الطبيب:</strong> ${record.doctorName}</div>` : ''}
    `;
    
    container.appendChild(card);
  };
  
  const renderMedicalTimeline = (container, patientId) => {
    container.innerHTML = '';
    
    const records = getPatientRecords(patientId);
    
    if (records.length === 0) {
      container.innerHTML = '<div class="no-records">لا توجد سجلات طبية</div>';
      return;
    }
    
    const timeline = document.createElement('div');
    timeline.className = 'medical-timeline';
    
    records.forEach((record, index) => {
      const item = document.createElement('div');
      item.className = 'timeline-item';
      
      const date = new Date(record.date).toLocaleDateString('ar-IQ', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
      
      item.innerHTML = `
        <div class="timeline-dot"></div>
        <div class="timeline-content">
          <div class="timeline-date">${date}</div>
          <div class="timeline-type">${record.type}</div>
          <div class="timeline-diagnosis">${record.diagnosis || 'بدون تشخيص'}</div>
        </div>
      `;
      
      item.onclick = () => {
        window.MedicalRecords.renderMedicalRecord(container, record);
      };
      
      timeline.appendChild(item);
    });
    
    container.appendChild(timeline);
  };
  
  return {
    addRecord: addMedicalRecord,
    getRecords: getPatientRecords,
    updateRecord: updateMedicalRecord,
    deleteRecord: deleteMedicalRecord,
    addVitalSigns,
    getVitalSignsHistory,
    generateSummary: generateMedicalSummary,
    renderRecord: renderMedicalRecord,
    renderTimeline: renderMedicalTimeline
  };
})();
