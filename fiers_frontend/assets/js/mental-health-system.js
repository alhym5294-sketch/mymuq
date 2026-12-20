window.MentalHealthSystem = (function(){
  const STORAGE_KEY = 'mental_health';
  
  const getMentalHealthData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { assessments: [], sessions: [], moodLogs: [], crisisAlerts: [] };
  };
  
  const saveMentalHealthData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createAssessment = (assessment) => {
    const data = getMentalHealthData();
    
    const newAssessment = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: assessment.patientId,
      patientName: assessment.patientName || '',
      therapistId: assessment.therapistId,
      therapistName: assessment.therapistName || '',
      type: assessment.type || 'general',
      date: assessment.date || new Date().toISOString().split('T')[0],
      phq9Score: assessment.phq9Score || null,
      gad7Score: assessment.gad7Score || null,
      riskLevel: assessment.riskLevel || 'low',
      notes: assessment.notes || '',
      recommendations: assessment.recommendations || [],
      createdAt: Date.now()
    };
    
    data.assessments.push(newAssessment);
    saveMentalHealthData(data);
    
    return newAssessment;
  };
  
  const logMood = (moodLog) => {
    const data = getMentalHealthData();
    
    const newLog = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: moodLog.patientId,
      date: moodLog.date || new Date().toISOString().split('T')[0],
      mood: moodLog.mood || 'neutral',
      energy: moodLog.energy || 5,
      sleep: moodLog.sleep || 5,
      stress: moodLog.stress || 5,
      notes: moodLog.notes || '',
      createdAt: Date.now()
    };
    
    data.moodLogs.push(newLog);
    saveMentalHealthData(data);
    
    return newLog;
  };
  
  const createSession = (session) => {
    const data = getMentalHealthData();
    
    const newSession = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: session.patientId,
      therapistId: session.therapistId,
      date: session.date || new Date().toISOString().split('T')[0],
      duration: session.duration || 50,
      type: session.type || 'individual',
      topics: session.topics || [],
      notes: session.notes || '',
      homework: session.homework || '',
      nextSession: session.nextSession || null,
      createdAt: Date.now()
    };
    
    data.sessions.push(newSession);
    saveMentalHealthData(data);
    
    return newSession;
  };
  
  const getPatientMoodLogs = (patientId, startDate, endDate) => {
    const data = getMentalHealthData();
    let logs = data.moodLogs.filter(l => l.patientId === patientId);
    
    if (startDate) logs = logs.filter(l => l.date >= startDate);
    if (endDate) logs = logs.filter(l => l.date <= endDate);
    
    return logs.sort((a, b) => b.date - a.date);
  };
  
  const createCrisisAlert = (alert) => {
    const data = getMentalHealthData();
    
    const newAlert = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: alert.patientId,
      patientName: alert.patientName || '',
      severity: alert.severity || 'moderate',
      type: alert.type || 'self_harm',
      reportedAt: Date.now(),
      resolved: false,
      resolvedAt: null,
      notes: alert.notes || ''
    };
    
    data.crisisAlerts.push(newAlert);
    saveMentalHealthData(data);
    
    // Urgent notification
    window.NotificationSystem.add({
      type: 'crisis',
      title: '🚨 تنبيه أزمة',
      message: `حالة أزمة: ${alert.patientName}`,
      priority: 'high',
      link: null
    });
    
    return newAlert;
  };
  
  return {
    createAssessment,
    logMood,
    createSession,
    getPatientMoodLogs,
    createCrisisAlert
  };
})();
