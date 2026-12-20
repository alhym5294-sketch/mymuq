/* إدارة بيانات الامتحانات الإلكترونية */
const ExamsData = {
  _storageKey: 'school_erp_exams',
  _resultsKey: 'school_erp_exam_results',

  getExams() {
    const data = Utils.storage.get(this._storageKey);
    if (data && data.length > 0) return data;

    // بيانات تجريبية
    const sampleExams = [
      {
        id: 'EX-001',
        name: 'امتحان الرياضيات النصفي',
        subject: 'math',
        grade: '10',
        duration: 60,
        totalMarks: 100,
        passingMarks: 60,
        questions: [
          {
            id: 'Q1',
            type: 'multipleChoice',
            text: 'ما قيمة س في المعادلة 2س + 5 = 15؟',
            options: ['س = 5', 'س = 10', 'س = 15', 'س = 20'],
            correctAnswer: 'A',
            marks: 10
          },
          {
            id: 'Q2',
            type: 'multipleChoice',
            text: 'ما مساحة دائرة نصف قطرها 5؟',
            options: ['25π', '50π', '10π', '5π'],
            correctAnswer: 'A',
            marks: 10
          },
          {
            id: 'Q3',
            type: 'trueFalse',
            text: 'مجموع زوايا المثلث يساوي 180 درجة.',
            options: ['صح', 'خطأ'],
            correctAnswer: 'A',
            marks: 5
          },
          {
            id: 'Q4',
            type: 'shortAnswer',
            text: 'أحل: 3س - 7 = 14',
            correctAnswer: '7',
            marks: 15
          },
          {
            id: 'Q5',
            type: 'multipleChoice',
            text: 'ما الجذر التربيعي للعدد 144؟',
            options: ['10', '11', '12', '13'],
            correctAnswer: 'C',
            marks: 10
          }
        ],
        status: 'active',
        startDate: '2024-10-15',
        endDate: '2024-10-20',
        instructions: [
          'اقرأ كل سؤال بعناية قبل الإجابة',
          'يمكنك التنقل بحرية بين الأسئلة',
          'اضغط على "إرسال" عند الانتهاء من جميع الأسئلة',
          'لا يمكنك تغيير إجاباتك بعد الإرسال'
        ],
        settings: {
          autoGrade: true,
          randomize: false,
          showResults: true,
          allowRetake: false,
          maxAttempts: 1
        },
        createdBy: 'admin@school.iq',
        createdAt: '2024-10-01'
      },
      {
        id: 'EX-002',
        name: 'اختبار العلوم - الفصل 5',
        subject: 'science',
        grade: '9',
        duration: 45,
        totalMarks: 50,
        passingMarks: 30,
        questions: [
          {
            id: 'Q1',
            type: 'multipleChoice',
            text: 'ما الرمز الكيميائي للماء؟',
            options: ['H2O', 'CO2', 'NaCl', 'O2'],
            correctAnswer: 'A',
            marks: 10
          },
          {
            id: 'Q2',
            type: 'trueFalse',
            text: 'تحدث عملية البناء الضوئي في جذور النباتات.',
            options: ['صح', 'خطأ'],
            correctAnswer: 'B',
            marks: 5
          }
        ],
        status: 'scheduled',
        startDate: '2024-10-25',
        endDate: '2024-10-30',
        instructions: [
          'أجب عن جميع الأسئلة بأفضل ما لديك من قدرة',
          'استخدم المصطلحات العلمية عند الحاجة'
        ],
        settings: {
          autoGrade: true,
          randomize: true,
          showResults: false,
          allowRetake: true,
          maxAttempts: 2
        },
        createdBy: 'admin@school.iq',
        createdAt: '2024-10-05'
      },
      {
        id: 'EX-003',
        name: 'اختبار قواعد اللغة الإنجليزية',
        subject: 'english',
        grade: '8',
        duration: 30,
        totalMarks: 40,
        passingMarks: 24,
        questions: [
          {
            id: 'Q1',
            type: 'multipleChoice',
            text: 'اختر الصيغة الصحيحة: She ___ to school every day.',
            options: ['go', 'goes', 'going', 'gone'],
            correctAnswer: 'B',
            marks: 5
          }
        ],
        status: 'completed',
        startDate: '2024-09-15',
        endDate: '2024-09-20',
        instructions: [
          'انتبه إلى القواعد والإملاء'
        ],
        settings: {
          autoGrade: true,
          randomize: false,
          showResults: true,
          allowRetake: false,
          maxAttempts: 1
        },
        createdBy: 'admin@school.iq',
        createdAt: '2024-09-01'
      }
    ];

    Utils.storage.set(this._storageKey, sampleExams);
    return sampleExams;
  },

  saveExams(exams) {
    Utils.storage.set(this._storageKey, exams);
  },

  addExam(exam) {
    const exams = this.getExams();
    const newExam = {
      ...exam,
      id: `EX-${String(exams.length + 1).padStart(3, '0')}`,
      status: 'scheduled',
      createdBy: Utils.storage.get('auth')?.email || 'admin',
      createdAt: new Date().toISOString().split('T')[0]
    };
    exams.push(newExam);
    this.saveExams(exams);
    return newExam;
  },

  updateExam(id, updates) {
    const exams = this.getExams();
    const index = exams.findIndex(e => e.id === id);
    if (index !== -1) {
      exams[index] = { ...exams[index], ...updates };
      this.saveExams(exams);
      return exams[index];
    }
    return null;
  },

  deleteExam(id) {
    const exams = this.getExams();
    const filtered = exams.filter(e => e.id !== id);
    this.saveExams(filtered);
    return filtered.length !== exams.length;
  },

  getExamById(id) {
    const exams = this.getExams();
    return exams.find(e => e.id === id);
  },

  searchExams(query) {
    const exams = this.getExams();
    const q = query.toLowerCase();
    return exams.filter(e =>
      e.name.toLowerCase().includes(q) ||
      e.subject.toLowerCase().includes(q) ||
      e.grade.includes(q)
    );
  },

  filterExams(filters) {
    let exams = this.getExams();

    if (filters.subject) {
      exams = exams.filter(e => e.subject === filters.subject);
    }

    if (filters.status) {
      exams = exams.filter(e => e.status === filters.status);
    }

    return exams;
  },

  getStats() {
    const exams = this.getExams();
    return {
      total: exams.length,
      active: exams.filter(e => e.status === 'active').length,
      scheduled: exams.filter(e => e.status === 'scheduled').length,
      completed: exams.filter(e => e.status === 'completed').length
    };
  },

  // إدارة النتائج
  getResults(examId) {
    const results = Utils.storage.get(this._resultsKey) || [];
    if (examId) {
      return results.filter(r => r.examId === examId);
    }
    return results;
  },

  saveResult(result) {
    const results = Utils.storage.get(this._resultsKey) || [];
    results.push(result);
    Utils.storage.set(this._resultsKey, results);
  },

  calculateScore(exam, answers) {
    let score = 0;
    let correct = 0;

    exam.questions.forEach((question, index) => {
      const userAnswer = answers[index];
      if (question.type === 'multipleChoice' || question.type === 'trueFalse') {
        if (userAnswer === question.correctAnswer) {
          score += question.marks;
          correct++;
        }
      } else if (question.type === 'shortAnswer') {
        if (userAnswer && userAnswer.toLowerCase().trim() === question.correctAnswer.toLowerCase().trim()) {
          score += question.marks;
          correct++;
        }
      }
      // أسئلة المقال تحتاج تصحيحاً يدوياً
    });

    return {
      score,
      correct,
      total: exam.questions.length,
      percentage: Math.round((score / exam.totalMarks) * 100),
      passed: score >= exam.passingMarks
    };
  }
};
