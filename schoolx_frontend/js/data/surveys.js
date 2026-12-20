/* بيانات الاستبيانات والتقييمات — بيانات تجريبية */

const SurveysData = {
  surveys: [
    {
      id: 1,
      title: 'رضا الطلاب - الفصل الأول 2024',
      type: 'student',
      targetAudience: 'all_students',
      questions: 15,
      responses: 234,
      totalRecipients: 300,
      status: 'active',
      createdDate: '2024-11-01',
      dueDate: '2024-11-30',
      averageRating: 4.2
    },
    {
      id: 2,
      title: 'تقييم المعلمين - الربع الثالث',
      type: 'teacher',
      targetAudience: 'students',
      questions: 10,
      responses: 189,
      totalRecipients: 250,
      status: 'active',
      createdDate: '2024-10-15',
      dueDate: '2024-11-15',
      averageRating: 4.5
    },
    {
      id: 3,
      title: 'ملاحظات أولياء الأمور - مرافق المدرسة',
      type: 'parent',
      targetAudience: 'all_parents',
      questions: 12,
      responses: 156,
      totalRecipients: 400,
      status: 'closed',
      createdDate: '2024-09-01',
      dueDate: '2024-10-15',
      averageRating: 3.8
    },
    {
      id: 4,
      title: 'استبيان خدمات المقصف',
      type: 'student',
      targetAudience: 'all_students',
      questions: 8,
      responses: 0,
      totalRecipients: 300,
      status: 'draft',
      createdDate: '2024-11-05',
      dueDate: '2024-12-01',
      averageRating: 0
    },
    {
      id: 5,
      title: 'تقييم طرق التدريس',
      type: 'teacher',
      targetAudience: 'students',
      questions: 12,
      responses: 312,
      totalRecipients: 350,
      status: 'closed',
      createdDate: '2024-08-15',
      dueDate: '2024-09-30',
      averageRating: 4.3
    },
    {
      id: 6,
      title: 'رضا أولياء الأمور عن التواصل',
      type: 'parent',
      targetAudience: 'all_parents',
      questions: 10,
      responses: 89,
      totalRecipients: 400,
      status: 'active',
      createdDate: '2024-10-20',
      dueDate: '2024-11-20',
      averageRating: 4.0
    }
  ],

  surveyQuestions: {
    1: [
      { id: 1, question: 'ما مدى رضاكم عن جودة التعليم بشكل عام؟', type: 'rating', scale: 5 },
      { id: 2, question: 'كيف تقيمون طرق التدريس؟', type: 'rating', scale: 5 },
      { id: 3, question: 'هل مرافق الصفوف كافية؟', type: 'rating', scale: 5 },
      { id: 4, question: 'ما مدى دعم المعلمين للطلاب؟', type: 'rating', scale: 5 },
      { id: 5, question: 'هل تشعر بالأمان في المدرسة؟', type: 'rating', scale: 5 }
    ],
    2: [
      { id: 1, question: 'يقوم المعلم بشرح المفاهيم بوضوح', type: 'rating', scale: 5 },
      { id: 2, question: 'المعلم متاح وسهل التواصل معه', type: 'rating', scale: 5 },
      { id: 3, question: 'يقدم المعلم ملاحظات مفيدة', type: 'rating', scale: 5 },
      { id: 4, question: 'يدير المعلم الصف بفعالية', type: 'rating', scale: 5 }
    ]
  },

  surveyResponses: {
    1: [
      { studentId: 1, responses: { 1: 5, 2: 4, 3: 4, 4: 5, 5: 5 }, submittedDate: '2024-11-02' },
      { studentId: 2, responses: { 1: 4, 2: 5, 3: 3, 4: 4, 5: 4 }, submittedDate: '2024-11-03' }
    ]
  },

  getSurveys() {
    return this.surveys;
  },

  getSurveyById(id) {
    return this.surveys.find(s => s.id === id);
  },

  getSurveysByType(type) {
    return this.surveys.filter(s => s.type === type);
  },

  getSurveyQuestions(surveyId) {
    return this.surveyQuestions[surveyId] || [];
  },

  getSurveyResponses(surveyId) {
    return this.surveyResponses[surveyId] || [];
  },

  createSurvey(surveyData) {
    const newSurvey = {
      id: this.surveys.length + 1,
      ...surveyData,
      responses: 0,
      totalRecipients: 0,
      status: 'draft',
      createdDate: new Date().toISOString().split('T')[0],
      averageRating: 0
    };
    this.surveys.push(newSurvey);
    return newSurvey;
  },

  updateSurvey(id, updates) {
    const survey = this.surveys.find(s => s.id === id);
    if (survey) {
      Object.assign(survey, updates);
      return survey;
    }
    return null;
  },

  deleteSurvey(id) {
    const index = this.surveys.findIndex(s => s.id === id);
    if (index > -1) {
      this.surveys.splice(index, 1);
      return true;
    }
    return false;
  },

  getStats() {
    const totalSurveys = this.surveys.length;
    const activeSurveys = this.surveys.filter(s => s.status === 'active').length;
    const totalResponses = this.surveys.reduce((sum, s) => sum + s.responses, 0);
    const avgCompletion = totalSurveys > 0
      ? Math.round((this.surveys.reduce((sum, s) => sum + (s.totalRecipients > 0 ? (s.responses / s.totalRecipients) * 100 : 0), 0) / totalSurveys))
      : 0;

    return {
      total: totalSurveys,
      active: activeSurveys,
      responses: totalResponses,
      completion: avgCompletion
    };
  }
};
