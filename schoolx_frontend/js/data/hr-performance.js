/* بيانات تقييم أداء الموظفين — بيانات تجريبية */

const HrPerformanceData = {
  evaluations: [
    {
      id: 1,
      employeeId: 1,
      employeeName: 'سارة محمد',
      department: 'teaching',
      position: 'معلمة رياضيات',
      evaluationPeriod: '2024-2025',
      overallScore: 92,
      rating: 'excellent',
      evaluator: 'أحمد حسن',
      evaluatedDate: '2024-10-15',
      status: 'completed',
      criteriaScores: {
        teachingQuality: 95,
        punctuality: 90,
        teamwork: 88,
        innovation: 92,
        communication: 94
      }
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      department: 'teaching',
      position: 'معلم فيزياء',
      evaluationPeriod: '2024-2025',
      overallScore: 85,
      rating: 'good',
      evaluator: 'أحمد حسن',
      evaluatedDate: '2024-10-15',
      status: 'completed',
      criteriaScores: {
        teachingQuality: 88,
        punctuality: 85,
        teamwork: 82,
        innovation: 84,
        communication: 86
      }
    },
    {
      id: 3,
      employeeId: 3,
      employeeName: 'فاطمة الزهراء',
      department: 'teaching',
      position: 'معلمة أحياء',
      evaluationPeriod: '2024-2025',
      overallScore: 78,
      rating: 'satisfactory',
      evaluator: 'أحمد حسن',
      evaluatedDate: '2024-10-15',
      status: 'pending',
      criteriaScores: {
        teachingQuality: 80,
        punctuality: 75,
        teamwork: 78,
        innovation: 76,
        communication: 80
      }
    },
    {
      id: 4,
      employeeId: 4,
      employeeName: 'عمر خالد',
      department: 'admin',
      position: 'محاسب',
      evaluationPeriod: '2024-2025',
      overallScore: 88,
      rating: 'good',
      evaluator: 'أحمد حسن',
      evaluatedDate: '2024-10-15',
      status: 'completed',
      criteriaScores: {
        teachingQuality: 0,
        punctuality: 90,
        teamwork: 85,
        innovation: 88,
        communication: 87
      }
    }
  ],

  teacherPerformance: [
    {
      id: 1,
      teacherId: 1,
      teacherName: 'سارة محمد',
      subject: 'الرياضيات',
      currentScore: 92,
      previousScore: 88,
      trend: 'improving'
    },
    {
      id: 2,
      teacherId: 2,
      teacherName: 'علي حسن',
      subject: 'الفيزياء',
      currentScore: 85,
      previousScore: 82,
      trend: 'improving'
    },
    {
      id: 3,
      teacherId: 3,
      teacherName: 'فاطمة الزهراء',
      subject: 'الأحياء',
      currentScore: 78,
      previousScore: 80,
      trend: 'declining'
    }
  ],

  staffPerformance: [
    {
      id: 1,
      staffId: 4,
      staffName: 'عمر خالد',
      position: 'محاسب',
      currentScore: 88,
      previousScore: 85,
      trend: 'improving'
    }
  ],

  criteria: [
    {
      id: 1,
      name: 'جودة التدريس',
      category: 'teaching',
      weight: 30,
      description: 'قدرة المعلم على شرح المادة بوضوح وإيصال المعلومات للطلاب'
    },
    {
      id: 2,
      name: 'المواعدة',
      category: 'behavior',
      weight: 15,
      description: 'الالتزام بالمواعد والوصول في الوقت المحدد'
    },
    {
      id: 3,
      name: 'العمل الجماعي',
      category: 'behavior',
      weight: 15,
      description: 'التعاون مع الزملاء والمشاركة في الأنشطة المدرسية'
    },
    {
      id: 4,
      name: 'الابتكار',
      category: 'skills',
      weight: 20,
      description: 'قدرة على تطوير أساليب تدريس جديدة ومبتكرة'
    },
    {
      id: 5,
      name: 'التواصل',
      category: 'skills',
      weight: 20,
      description: 'التواصل الفعال مع الطلاب وأولياء الأمور والإدارة'
    }
  ],

  getEvaluations() {
    return this.evaluations;
  },

  getTeacherPerformance() {
    return this.teacherPerformance;
  },

  getStaffPerformance() {
    return this.staffPerformance;
  },

  getCriteria() {
    return this.criteria;
  },

  addEvaluation(evaluationData) {
    const newEvaluation = {
      id: this.evaluations.length + 1,
      ...evaluationData,
      status: 'pending',
      evaluatedDate: null
    };
    this.evaluations.push(newEvaluation);
    return newEvaluation;
  },

  updateEvaluationStatus(id, status) {
    const evaluation = this.evaluations.find(e => e.id === id);
    if (evaluation) {
      evaluation.status = status;
      evaluation.evaluatedDate = status === 'completed' ? new Date().toISOString().split('T')[0] : null;
      return evaluation;
    }
    return null;
  },

  addCriterion(criterionData) {
    const newCriterion = {
      id: this.criteria.length + 1,
      ...criterionData
    };
    this.criteria.push(newCriterion);
    return newCriterion;
  },

  deleteCriterion(id) {
    const index = this.criteria.findIndex(c => c.id === id);
    if (index > -1) {
      this.criteria.splice(index, 1);
      return true;
    }
    return false;
  },

  getStats() {
    const total = this.evaluations.length;
    const completed = this.evaluations.filter(e => e.status === 'completed').length;
    const pending = this.evaluations.filter(e => e.status === 'pending').length;
    const avgScore = total > 0 ? Math.round(this.evaluations.reduce((sum, e) => sum + e.overallScore, 0) / total) : 0;

    return {
      total: total,
      completed: completed,
      pending: pending,
      avg: avgScore
    };
  }
};
