window.RecommendationSystem = (function(){
  const STORAGE_KEY = 'recommendations';
  
  const getRecommendations = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveRecommendations = (recommendations) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(recommendations));
  };
  
  const generatePatientRecommendations = (patientId) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const patient = patients.find(p => p.id === patientId);
    
    if (!patient) return [];
    
    const recommendations = [];
    const records = patient.medicalRecords || [];
    const vitalSigns = patient.vitalSignsHistory || [];
    
    // Analyze vital signs for health alerts
    if (vitalSigns.length > 0) {
      const latestVitals = vitalSigns[0];
      
      if (latestVitals.bloodPressure) {
        const bp = latestVitals.bloodPressure.split('/');
        if (bp.length === 2) {
          const systolic = parseInt(bp[0]);
          const diastolic = parseInt(bp[1]);
          
          if (systolic > 140 || diastolic > 90) {
            recommendations.push({
              id: Date.now() + '1',
              type: 'alert',
              category: 'blood_pressure',
              title: 'تنبيه: ضغط الدم مرتفع',
              description: 'آخر قراءة لضغط الدم تشير إلى ارتفاع. يُنصح باستشارة الطبيب.',
              priority: 'high',
              suggestedAction: 'زيارة طبيب القلب',
              createdAt: Date.now()
            });
          }
        }
      }
      
      if (latestVitals.heartRate && latestVitals.heartRate > 100) {
        recommendations.push({
          id: Date.now() + '2',
          type: 'alert',
          category: 'heart_rate',
          title: 'تنبيه: معدل نبض القلب مرتفع',
          description: 'معدل نبض القلب يبدو أعلى من المعدل الطبيعي.',
          priority: 'medium',
          suggestedAction: 'مراقبة واستشارة الطبيب إذا استمر',
          createdAt: Date.now()
        });
      }
      
      if (latestVitals.temperature && latestVitals.temperature > 37.5) {
        recommendations.push({
          id: Date.now() + '3',
          type: 'alert',
          category: 'temperature',
          title: 'تنبيه: حرارة مرتفعة',
          description: 'درجة الحرارة تشير إلى وجود حمى.',
          priority: 'high',
          suggestedAction: 'استشارة طبيب العام',
          createdAt: Date.now()
        });
      }
    }
    
    // Analyze medical records for follow-up needs
    records.forEach(record => {
      const recordDate = new Date(record.date);
      const daysSince = Math.floor((Date.now() - recordDate) / (1000 * 60 * 60 * 24));
      
      if (record.followUpDate) {
        const followUpDate = new Date(record.followUpDate);
        const daysUntilFollowUp = Math.floor((followUpDate - Date.now()) / (1000 * 60 * 60 * 24));
        
        if (daysUntilFollowUp <= 7 && daysUntilFollowUp >= 0) {
          recommendations.push({
            id: Date.now() + '4',
            type: 'followup',
            category: 'appointment',
            title: 'متابعة قريبة',
            description: `لديك موعد متابعة في ${daysUntilFollowUp} يوم`,
            priority: 'medium',
            suggestedAction: 'حجز الموعد',
            recordId: record.id,
            createdAt: Date.now()
          });
        } else if (daysUntilFollowUp < 0 && Math.abs(daysUntilFollowUp) <= 3) {
          recommendations.push({
            id: Date.now() + '5',
            type: 'urgent',
            category: 'appointment',
            title: 'فوت موعد المتابعة',
            description: `لقد فات موعد المتابعة بـ ${Math.abs(daysUntilFollowUp)} يوم`,
            priority: 'high',
            suggestedAction: 'حجز موعد جديد فوراً',
            recordId: record.id,
            createdAt: Date.now()
          });
        }
      }
      
      // Check for chronic conditions
      if (record.diagnosis) {
        const chronicConditions = ['سكري', 'ضغط', 'قلب', 'كلى', 'سرطان'];
        chronicConditions.forEach(condition => {
          if (record.diagnosis.includes(condition)) {
            recommendations.push({
              id: Date.now() + '6',
              type: 'maintenance',
              category: 'chronic',
              title: `إدارة ${condition}`,
              description: 'يُنصح بمتابعة دورية للحالة المزمنة',
              priority: 'medium',
              suggestedAction: 'حجز موعد متابعة شهرية',
              createdAt: Date.now()
            });
          }
        });
      }
    });
    
    // Check medication adherence
    const medications = [];
    records.forEach(record => {
      if (record.medications) {
        medications.push(...record.medications);
      }
    });
    
    if (medications.length > 0) {
      recommendations.push({
        id: Date.now() + '7',
        type: 'reminder',
        category: 'medication',
        title: 'تذكير بالأدوية',
        description: `لديك ${medications.length} أدوية موصوفة. تأكد من الالتزام بالجرعات.`,
        priority: 'low',
        suggestedAction: 'تفعيل تذكيرات الأدوية',
        createdAt: Date.now()
      });
    }
    
    // Preventive care recommendations
    const age = patient.age || 0;
    
    if (age >= 40 && age < 50) {
      recommendations.push({
        id: Date.now() + '8',
        type: 'preventive',
        category: 'screening',
        title: 'فحوصات وقائية - الأربعينات',
        description: 'يُنصح بإجراء فحوصات الكوليسترول، السكر، وضغط الدم بانتظام.',
        priority: 'low',
        suggestedAction: 'حجز فحوصات دورية',
        createdAt: Date.now()
      });
    } else if (age >= 50) {
      recommendations.push({
        id: Date.now() + '9',
        type: 'preventive',
        category: 'screening',
        title: 'فحوصات وقائية - الخمسينات',
        description: 'يُنصح بإجراء فحوصات الكوليسترول، السكر، ضغط الدم، والفحوصات الشعاعية.',
        priority: 'medium',
        suggestedAction: 'حجز فحوصات شاملة',
        createdAt: Date.now()
      });
    }
    
    // Remove duplicates
    const uniqueRecommendations = recommendations.filter((rec, index, self) =>
      index === self.findIndex(r => r.title === rec.title)
    );
    
    // Sort by priority
    const priorityOrder = { high: 0, medium: 1, low: 2 };
    uniqueRecommendations.sort((a, b) => priorityOrder[a.priority] - priorityOrder[b.priority]);
    
    return uniqueRecommendations;
  };
  
  const generateStaffRecommendations = (staffPin) => {
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    const staffMember = staff.find(s => s.pin === staffPin);
    
    if (!staffMember) return [];
    
    const recommendations = [];
    const requests = JSON.parse(localStorage.getItem('requests') || '[]');
    const staffRequests = requests.filter(r => r.pin === staffPin);
    
    // Check for pending requests
    const pendingRequests = staffRequests.filter(r => r.status === 'new' || r.status === 'in_progress');
    if (pendingRequests.length > 0) {
      recommendations.push({
        id: Date.now() + '1',
        type: 'action',
        category: 'requests',
        title: `${pendingRequests.length} طبات معلقة`,
        description: 'لديك طبات بحاجة إلى معالجة',
        priority: 'high',
        suggestedAction: 'مراجعة الطلبات',
        createdAt: Date.now()
      });
    }
    
    // Check for overdue follow-ups
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const staffPatients = patients.filter(p => {
      const patientRequests = requests.filter(r => r.patientId === p.id && r.pin === staffPin);
      return patientRequests.length > 0;
    });
    
    staffPatients.forEach(patient => {
      const records = patient.medicalRecords || [];
      records.forEach(record => {
        if (record.doctorId === staffMember.id && record.followUpDate) {
          const followUpDate = new Date(record.followUpDate);
          const daysSince = Math.floor((Date.now() - followUpDate) / (1000 * 60 * 60 * 24));
          
          if (daysSince > 30) {
            recommendations.push({
              id: Date.now() + '2',
              type: 'followup',
              category: 'patient',
              title: `متابعة متأخرة: ${patient.name}`,
              description: `لمتابعة متأخرة بـ ${daysSince} يوم`,
              priority: 'medium',
              suggestedAction: 'التواصل مع المريض',
              patientId: patient.id,
              createdAt: Date.now()
            });
          }
        }
      });
    });
    
    // Performance insights
    const completedRequests = staffRequests.filter(r => r.status === 'completed');
    if (completedRequests.length > 0) {
      const avgResponseTime = calculateAverageResponseTime(staffRequests);
      
      if (avgResponseTime > 24) {
        recommendations.push({
          id: Date.now() + '3',
          type: 'insight',
          category: 'performance',
          title: 'تحسين وقت الاستجابة',
          description: `متوسط وقت الاستجابة الحالي ${avgResponseTime.toFixed(1)} ساعة. يُنصح بالتحسين.`,
          priority: 'low',
          suggestedAction: 'مراجعة سير العمل',
          createdAt: Date.now()
        });
      }
    }
    
    return recommendations;
  };
  
  const calculateAverageResponseTime = (requests) => {
    const completed = requests.filter(r => r.status === 'completed');
    if (completed.length === 0) return 0;
    
    const responseTimes = completed.map(r => {
      const created = new Date(r.ts);
      const completed = new Date(r.updatedAt || r.ts);
      return (completed - created) / (1000 * 60 * 60);
    });
    
    return responseTimes.reduce((sum, time) => sum + time, 0) / responseTimes.length;
  };
  
  const renderRecommendations = (container, recommendations, onAction = null) => {
    container.innerHTML = '';
    
    if (!recommendations || recommendations.length === 0) {
      container.innerHTML = '<div class="no-recommendations">لا توجد توصيات حالياً</div>';
      return;
    }
    
    const list = document.createElement('div');
    list.className = 'recommendations-list';
    
    recommendations.forEach(rec => {
      const item = document.createElement('div');
      item.className = `recommendation-item priority-${rec.priority}`;
      
      const typeIcons = {
        alert: '⚠️',
        followup: '🔄',
        urgent: '🚨',
        maintenance: '🏥',
        reminder: '💊',
        preventive: '🛡️',
        action: '📋',
        insight: '💡'
      };
      
      const priorityBadges = {
        high: 'عالية',
        medium: 'متوسطة',
        low: 'منخفضة'
      };
      
      item.innerHTML = `
        <div class="rec-icon">${typeIcons[rec.type] || '💡'}</div>
        <div class="rec-content">
          <div class="rec-header">
            <div class="rec-title">${rec.title}</div>
            <div class="rec-priority priority-${rec.priority}">${priorityBadges[rec.priority]}</div>
          </div>
          <div class="rec-description">${rec.description}</div>
          <div class="rec-action">
            <strong>الإجراء المقترح:</strong> ${rec.suggestedAction}
          </div>
        </div>
        <button class="rec-action-btn">تنفيذ</button>
      `;
      
      item.querySelector('.rec-action-btn').onclick = () => {
        if (onAction) onAction(rec);
      };
      
      list.appendChild(item);
    });
    
    container.appendChild(list);
  };
  
  const renderRecommendationCard = (container, recommendation) => {
    container.innerHTML = '';
    
    const card = document.createElement('div');
    card.className = `recommendation-card priority-${recommendation.priority}`;
    
    const typeIcons = {
      alert: '⚠️',
      followup: '🔄',
      urgent: '🚨',
      maintenance: '🏥',
      reminder: '💊',
      preventive: '🛡️',
      action: '📋',
      insight: '💡'
    };
    
    card.innerHTML = `
      <div class="rec-card-header">
        <div class="rec-card-icon">${typeIcons[recommendation.type] || '💡'}</div>
        <div class="rec-card-title">${recommendation.title}</div>
      </div>
      <div class="rec-card-body">
        <p>${recommendation.description}</p>
        <div class="rec-card-action">
          <strong>الإجراء المقترح:</strong> ${recommendation.suggestedAction}
        </div>
      </div>
      <div class="rec-card-footer">
        <button class="btn primary rec-accept">قبول</button>
        <button class="btn dark rec-dismiss">تجاهل</button>
      </div>
    `;
    
    container.appendChild(card);
  };
  
  return {
    generatePatientRecommendations,
    generateStaffRecommendations,
    renderList: renderRecommendations,
    renderCard: renderRecommendationCard
  };
})();
