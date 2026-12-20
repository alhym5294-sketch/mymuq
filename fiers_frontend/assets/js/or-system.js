window.ORSystem = (function(){
  const STORAGE_KEY = 'or';
  
  const getORData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { schedules: [], logs: [], equipment: [] };
  };
  
  const saveORData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const scheduleSurgery = (schedule) => {
    const data = getORData();
    
    const newSchedule = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      orRoom: schedule.orRoom || 'OR-1',
      date: schedule.date || new Date().toISOString().split('T')[0],
      time: schedule.time || '09:00',
      duration: schedule.duration || 60,
      surgeon: schedule.surgeon || '',
      procedure: schedule.procedure || '',
      status: 'scheduled',
      createdAt: Date.now()
    };
    
    data.schedules.push(newSchedule);
    saveORData(data);
    
    return newSchedule;
  };
  
  const logORActivity = (log) => {
    const data = getORData();
    
    const newLog = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      orRoom: log.orRoom || '',
      timestamp: Date.now(),
      activity: log.activity || '',
      details: log.details || '',
      loggedBy: log.loggedBy || ''
    };
    
    data.logs.push(newLog);
    saveORData(data);
    
    return newLog;
  };
  
  return {
    scheduleSurgery,
    logActivity
  };
})();
