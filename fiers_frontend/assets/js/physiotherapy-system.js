window.PhysiotherapySystem = (function(){
  const STORAGE_KEY = 'physiotherapy';
  
  const getPhysioData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { plans: [], sessions: [], exercises: [], progress: [] };
  };
  
  const savePhysioData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createTreatmentPlan = (plan) => {
    const data = getPhysioData();
    
    const newPlan = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: plan.patientId,
      patientName: plan.patientName || '',
      therapistId: plan.therapistId,
      therapistName: plan.therapistName || '',
      diagnosis: plan.diagnosis || '',
      goals: plan.goals || [],
      exercises: plan.exercises || [],
      frequency: plan.frequency || 'weekly',
      duration: plan.duration || 4,
      startDate: plan.startDate || new Date().toISOString().split('T')[0],
      endDate: plan.endDate || null,
      notes: plan.notes || '',
      status: 'active',
      createdAt: Date.now(),
      updatedAt: Date.now()
    };
    
    // Calculate end date
    if (newPlan.duration && newPlan.startDate) {
      const start = new Date(newPlan.startDate);
      const end = new Date(start);
      end.setDate(end.getDate() + (newPlan.duration * 7));
      newPlan.endDate = end.toISOString().split('T')[0];
    }
    
    data.plans.push(newPlan);
    savePhysioData(data);
    
    return newPlan;
  };
  
  const getPatientPlans = (patientId) => {
    const data = getPhysioData();
    return data.plans.filter(p => p.patientId === patientId)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const getTherapistPlans = (therapistId) => {
    const data = getPhysioData();
    return data.plans.filter(p => p.therapistId === therapistId)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const addExercise = (exercise) => {
    const data = getPhysioData();
    
    const newExercise = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      name: exercise.name,
      description: exercise.description || '',
      category: exercise.category || 'general',
      instructions: exercise.instructions || '',
      sets: exercise.sets || 3,
      reps: exercise.reps || 10,
      duration: exercise.duration || null,
      difficulty: exercise.difficulty || 'beginner',
      equipment: exercise.equipment || [],
      imageUrl: exercise.imageUrl || '',
      videoUrl: exercise.videoUrl || '',
      createdAt: Date.now()
    };
    
    data.exercises.push(newExercise);
    savePhysioData(data);
    
    return newExercise;
  };
  
  const getExercises = (category = null) => {
    const data = getPhysioData();
    let exercises = data.exercises;
    
    if (category) {
      exercises = exercises.filter(e => e.category === category);
    }
    
    return exercises.sort((a, b) => a.name.localeCompare(b.name));
  };
  
  const createSession = (session) => {
    const data = getPhysioData();
    
    const newSession = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      planId: session.planId,
      patientId: session.patientId,
      therapistId: session.therapistId,
      date: session.date || new Date().toISOString().split('T')[0],
      duration: session.duration || 30,
      exercises: session.exercises || [],
      notes: session.notes || '',
      painLevel: session.painLevel || null,
      functionalScore: session.functionalScore || null,
      nextSessionDate: session.nextSessionDate || null,
      createdAt: Date.now()
    };
    
    data.sessions.push(newSession);
    savePhysioData(data);
    
    return newSession;
  };
  
  const getPatientSessions = (patientId) => {
    const data = getPhysioData();
    return data.sessions.filter(s => s.patientId === patientId)
      .sort((a, b) => b.date - a.date);
  };
  
  const updateProgress = (planId, progressData) => {
    const data = getPhysioData();
    
    const progress = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      planId,
      date: new Date().toISOString().split('T')[0],
      painLevel: progressData.painLevel || null,
      rangeOfMotion: progressData.rangeOfMotion || {},
      strength: progressData.strength || {},
      functionalAbility: progressData.functionalAbility || null,
      notes: progressData.notes || '',
      recordedBy: progressData.recordedBy || null
    };
    
    data.progress.push(progress);
    savePhysioData(data);
    
    return progress;
  };
  
  const getPlanProgress = (planId) => {
    const data = getPhysioData();
    return data.progress.filter(p => p.planId === planId)
      .sort((a, b) => b.date - a.date);
  };
  
  const renderTreatmentPlan = (container, plan) => {
    container.innerHTML = '';
    
    const card = document.createElement('div');
    card.className = 'treatment-plan-card';
    
    const startDate = new Date(plan.startDate).toLocaleDateString('ar-IQ');
    const endDate = plan.endDate ? new Date(plan.endDate).toLocaleDateString('ar-IQ') : 'غير محدد';
    
    card.innerHTML = `
      <div class="plan-header">
        <div class="plan-title">خطة العلاج</div>
        <div class="plan-status status-${plan.status}">${plan.status === 'active' ? 'نشطة' : 'منتهية'}</div>
      </div>
      <div class="plan-body">
        <div class="plan-info">
          <div><strong>المريض:</strong> ${plan.patientName}</div>
          <div><strong>المعالج:</strong> ${plan.therapistName}</div>
          <div><strong>التشخيص:</strong> ${plan.diagnosis}</div>
          <div><strong>المدة:</strong> ${plan.duration} أسابيع</div>
          <div><strong>من:</strong> ${startDate} <strong>إلى:</strong> ${endDate}</div>
        </div>
        <div class="plan-goals">
          <strong>الأهداف:</strong>
          <ul>${plan.goals.map(g => `<li>${g}</li>`).join('')}</ul>
        </div>
        <div class="plan-exercises">
          <strong>التمارين (${plan.exercises.length}):</strong>
          <div class="exercises-list">
            ${plan.exercises.map(e => `
              <div class="exercise-item">
                <div class="exercise-name">${e.name}</div>
                <div class="exercise-details">${e.sets} مجموعات × ${e.reps} تكرار</div>
              </div>
            `).join('')}
          </div>
        </div>
        ${plan.notes ? `<div class="plan-notes"><strong>ملاحظات:</strong> ${plan.notes}</div>` : ''}
      </div>
    `;
    
    container.appendChild(card);
  };
  
  const renderProgressChart = (container, planId) => {
    container.innerHTML = '';
    
    const progressData = getPlanProgress(planId);
    
    if (progressData.length === 0) {
      container.innerHTML = '<div class="no-progress">لا توجد بيانات تقدم</div>';
      return;
    }
    
    const chart = document.createElement('div');
    chart.className = 'progress-chart';
    
    // Pain level chart
    const painLevels = progressData.map(p => p.painLevel).filter(Boolean);
    if (painLevels.length > 0) {
      const maxPain = Math.max(...painLevels);
      chart.innerHTML += `
        <div class="chart-section">
          <h3>مستوى الألم</h3>
          <div class="chart-bars">
            ${painLevels.map((level, i) => `
              <div class="chart-bar-item">
                <div class="bar" style="height: ${(level / 10) * 100}%"></div>
                <div class="bar-label">${i + 1}</div>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    }
    
    container.appendChild(chart);
  };
  
  return {
    createPlan: createTreatmentPlan,
    getPatientPlans,
    getTherapistPlans,
    addExercise,
    getExercises,
    createSession,
    getPatientSessions,
    updateProgress,
    getPlanProgress,
    renderPlan: renderTreatmentPlan,
    renderProgressChart
  };
})();
