window.PrescriptionSystem = (function(){
  const STORAGE_KEY = 'prescriptions';
  
  const getPrescriptionData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { prescriptions: [], templates: [] };
  };
  
  const savePrescriptionData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createPrescription = (prescription) => {
    const data = getPrescriptionData();
    
    const newPrescription = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: prescription.patientId,
      patientName: prescription.patientName || '',
      doctorId: prescription.doctorId,
      doctorName: prescription.doctorName || '',
      medications: prescription.medications || [],
      diagnosis: prescription.diagnosis || '',
      notes: prescription.notes || '',
      status: 'active',
      createdAt: Date.now(),
      filledAt: null
    };
    
    data.prescriptions.push(newPrescription);
    savePrescriptionData(data);
    
    return newPrescription;
  };
  
  const saveTemplate = (template) => {
    const data = getPrescriptionData();
    
    const newTemplate = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      name: template.name,
      category: template.category || 'general',
      medications: template.medications || [],
      notes: template.notes || '',
      createdAt: Date.now()
    };
    
    data.templates.push(newTemplate);
    savePrescriptionData(data);
    
    return newTemplate;
  };
  
  const getPatientPrescriptions = (patientId) => {
    const data = getPrescriptionData();
    return data.prescriptions.filter(p => p.patientId === patientId)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const getTemplates = (category = null) => {
    const data = getPrescriptionData();
    let templates = data.templates;
    
    if (category) {
      templates = templates.filter(t => t.category === category);
    }
    
    return templates.sort((a, b) => a.name.localeCompare(b.name));
  };
  
  return {
    create: createPrescription,
    saveTemplate,
    getPatientPrescriptions,
    getTemplates
  };
})();
