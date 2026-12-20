window.SurgerySystem = (function(){
  const STORAGE_KEY = 'surgery';
  
  const getSurgeryData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { surgeries: [], schedules: [], postOpNotes: [] };
  };
  
  const saveSurgeryData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const scheduleSurgery = (surgery) => {
    const data = getSurgeryData();
    
    const newSurgery = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: surgery.patientId,
      patientName: surgery.patientName || '',
      surgeonId: surgery.surgeonId,
      surgeonName: surgery.surgeonName || '',
      anesthesiologistId: surgery.anesthesiologistId || null,
      anesthesiologistName: surgery.anesthesiologistName || '',
      procedure: surgery.procedure || '',
      procedureType: surgery.procedureType || 'general',
      scheduledDate: surgery.scheduledDate,
      scheduledTime: surgery.scheduledTime || '09:00',
      duration: surgery.duration || 60,
      operatingRoom: surgery.operatingRoom || '',
      urgency: surgery.urgency || 'elective',
      preOpInstructions: surgery.preOpInstructions || [],
      risks: surgery.risks || [],
      status: 'scheduled',
      createdAt: Date.now()
    };
    
    data.surgeries.push(newSurgery);
    saveSurgeryData(data);
    
    return newSurgery;
  };
  
  const getPatientSurgeries = (patientId) => {
    const data = getSurgeryData();
    return data.surgeries.filter(s => s.patientId === patientId)
      .sort((a, b) => b.scheduledDate - a.scheduledDate);
  };
  
  const addPostOpNote = (note) => {
    const data = getSurgeryData();
    
    const newNote = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      surgeryId: note.surgeryId,
      date: note.date || new Date().toISOString().split('T')[0],
      vitalSigns: note.vitalSigns || {},
      painLevel: note.painLevel || null,
      notes: note.notes || '',
      complications: note.complications || [],
      recordedBy: note.recordedBy || '',
      createdAt: Date.now()
    };
    
    data.postOpNotes.push(newNote);
    saveSurgeryData(data);
    
    return newNote;
  };
  
  const getSurgeryPostOpNotes = (surgeryId) => {
    const data = getSurgeryData();
    return data.postOpNotes.filter(n => n.surgeryId === surgeryId)
      .sort((a, b) => b.date - a.date);
  };
  
  return {
    schedule: scheduleSurgery,
    getPatientSurgeries,
    addPostOpNote,
    getPostOpNotes
  };
})();
