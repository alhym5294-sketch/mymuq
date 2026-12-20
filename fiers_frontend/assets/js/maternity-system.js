window.MaternitySystem = (function(){
  const STORAGE_KEY = 'maternity';
  
  const getMaternityData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { pregnancies: [], prenatalVisits: [], deliveries: [], childRecords: [] };
  };
  
  const saveMaternityData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const registerPregnancy = (pregnancy) => {
    const data = getMaternityData();
    
    const newPregnancy = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: pregnancy.patientId,
      patientName: pregnancy.patientName || '',
      lmp: pregnancy.lmp || '',
      edd: pregnancy.edd || '',
      gravida: pregnancy.gravida || 1,
      para: pregnancy.para || 0,
      riskFactors: pregnancy.riskFactors || [],
      status: 'active',
      createdAt: Date.now()
    };
    
    data.pregnancies.push(newPregnancy);
    saveMaternityData(data);
    
    return newPregnancy;
  };
  
  const addPrenatalVisit = (visit) => {
    const data = getMaternityData();
    
    const newVisit = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      pregnancyId: visit.pregnancyId,
      date: visit.date || new Date().toISOString().split('T')[0],
      gestationalAge: visit.gestationalAge || '',
      bloodPressure: visit.bloodPressure || '',
      weight: visit.weight || null,
      fetalHeartRate: visit.fetalHeartRate || null,
      fundalHeight: visit.fundalHeight || null,
      notes: visit.notes || '',
      nextVisit: visit.nextVisit || null,
      createdAt: Date.now()
    };
    
    data.prenatalVisits.push(newVisit);
    saveMaternityData(data);
    
    return newVisit;
  };
  
  const recordDelivery = (delivery) => {
    const data = getMaternityData();
    
    const newDelivery = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      pregnancyId: delivery.pregnancyId,
      date: delivery.date || new Date().toISOString().split('T')[0],
      time: delivery.time || '',
      deliveryType: delivery.deliveryType || 'vaginal',
      babyGender: delivery.babyGender || '',
      babyWeight: delivery.babyWeight || null,
      babyLength: delivery.babyLength || null,
      apgarScore: delivery.apgarScore || [],
      complications: delivery.complications || [],
      recordedBy: delivery.recordedBy || '',
      createdAt: Date.now()
    };
    
    data.deliveries.push(newDelivery);
    saveMaternityData(data);
    
    return newDelivery;
  };
  
  return {
    registerPregnancy,
    addPrenatalVisit,
    recordDelivery
  };
})();
