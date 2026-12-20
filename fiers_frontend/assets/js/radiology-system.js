window.RadiologySystem = (function(){
  const STORAGE_KEY = 'radiology';
  
  const getRadiologyData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { studies: [], reports: [], appointments: [] };
  };
  
  const saveRadiologyData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const scheduleStudy = (study) => {
    const data = getRadiologyData();
    
    const newStudy = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: study.patientId,
      patientName: study.patientName || '',
      radiologistId: study.radiologistId || null,
      radiologistName: study.radiologistName || '',
      studyType: study.studyType || 'xray',
      bodyPart: study.bodyPart || '',
      indication: study.indication || '',
      scheduledDate: study.scheduledDate || new Date().toISOString().split('T')[0],
      scheduledTime: study.scheduledTime || '09:00',
      urgency: study.urgency || 'routine',
      status: 'scheduled',
      contrastUsed: study.contrastUsed || false,
      notes: study.notes || '',
      createdAt: Date.now()
    };
    
    data.studies.push(newStudy);
    saveRadiologyData(data);
    
    return newStudy;
  };
  
  const createReport = (report) => {
    const data = getRadiologyData();
    
    const newReport = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      studyId: report.studyId,
      radiologistId: report.radiologistId,
      radiologistName: report.radiologistName || '',
      findings: report.findings || '',
      impression: report.impression || '',
      recommendation: report.recommendation || '',
      images: report.images || [],
      status: 'completed',
      reportedAt: Date.now()
    };
    
    data.reports.push(newReport);
    saveRadiologyData(data);
    
    return newReport;
  };
  
  const getPatientStudies = (patientId) => {
    const data = getRadiologyData();
    return data.studies.filter(s => s.patientId === patientId)
      .sort((a, b) => b.scheduledDate - a.scheduledDate);
  };
  
  return {
    scheduleStudy,
    createReport,
    getPatientStudies
  };
})();
