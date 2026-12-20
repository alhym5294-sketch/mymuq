window.InfectionControlSystem = (function(){
  const STORAGE_KEY = 'infection_control';
  
  const getInfectionData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { reports: [], outbreaks: [], compliance: [] };
  };
  
  const saveInfectionData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const reportInfection = (report) => {
    const data = getInfectionData();
    
    const newReport = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: report.patientId,
      patientName: report.patientName || '',
      infectionType: report.infectionType || '',
      dateDetected: report.dateDetected || new Date().toISOString().split('T')[0],
      location: report.location || '',
      severity: report.severity || 'moderate',
      status: 'active',
      measures: report.measures || [],
      notes: report.notes || '',
      reportedBy: report.reportedBy || '',
      createdAt: Date.now()
    };
    
    data.reports.push(newReport);
    saveInfectionData(data);
    
    // Alert if outbreak
    const similarReports = data.reports.filter(r => 
      r.infectionType === newReport.infectionType && 
      r.status === 'active'
    );
    
    if (similarReports.length >= 3) {
      declareOutbreak({
        infectionType: newReport.infectionType,
        location: newReport.location,
        affectedCount: similarReports.length
      });
    }
    
    return newReport;
  };
  
  const declareOutbreak = (outbreak) => {
    const data = getInfectionData();
    
    const newOutbreak = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      infectionType: outbreak.infectionType || '',
      location: outbreak.location || '',
      startDate: outbreak.startDate || new Date().toISOString().split('T')[0],
      affectedCount: outbreak.affectedCount || 0,
      status: 'active',
      measures: outbreak.measures || [],
      resolvedAt: null,
      createdAt: Date.now()
    };
    
    data.outbreaks.push(newOutbreak);
    saveInfectionData(data);
    
    // Emergency notification
    window.NotificationSystem.add({
      type: 'outbreak',
      title: '🚨 تفشي عدوى',
      message: `${outbreak.infectionType} في ${outbreak.location}`,
      priority: 'high',
      link: null
    });
    
    return newOutbreak;
  };
  
  const resolveOutbreak = (outbreakId) => {
    const data = getInfectionData();
    const index = data.outbreaks.findIndex(o => o.id === outbreakId);
    
    if (index !== -1) {
      data.outbreaks[index].status = 'resolved';
      data.outbreaks[index].resolvedAt = Date.now();
      saveInfectionData(data);
    }
  };
  
  const logCompliance = (log) => {
    const data = getInfectionData();
    
    const newLog = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      date: log.date || new Date().toISOString().split('T')[0],
      area: log.area || '',
      checkType: log.checkType || 'general',
      score: log.score || 100,
      issues: log.issues || [],
      checkedBy: log.checkedBy || '',
      notes: log.notes || '',
      createdAt: Date.now()
    };
    
    data.compliance.push(newLog);
    saveInfectionData(data);
    
    return newLog;
  };
  
  return {
    reportInfection,
    declareOutbreak,
    resolveOutbreak,
    logCompliance
  };
})();
