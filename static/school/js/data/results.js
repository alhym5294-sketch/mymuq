/* بيانات النتائج — درجات الطلاب والأداء الدراسي */
const ResultsData = {
  _list: [],

  init() {
    const stored = Utils.storage.get('results_data');
    if (stored && stored.length) {
      this._list = stored;
    } else {
      this._list = this._generateMockData();
      Utils.storage.set('results_data', this._list);
    }
  },

  get list() {
    return this._list;
  },

  getById(id) {
    return this._list.find(item => item.id === id);
  },

  add(item) {
    const newItem = {
      id: 'RES-' + Date.now().toString(36).toUpperCase(),
      createdAt: new Date().toISOString(),
      ...item
    };
    this._list.unshift(newItem);
    Utils.storage.set('results_data', this._list);
    return newItem;
  },

  update(id, updates) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list[idx] = { ...this._list[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set('results_data', this._list);
      return this._list[idx];
    }
    return null;
  },

  delete(id) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list.splice(idx, 1);
      Utils.storage.set('results_data', this._list);
      return true;
    }
    return false;
  },

  _generateMockData() {
    return [
      {
        id: 'RES-001',
        studentId: 'ST-2024-0001',
        studentName: 'أحمد علي',
        grade: '10',
        section: 'A',
        subject: 'mathematics',
        term: 'midterm',
        score: 92,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-002',
        studentId: 'ST-2024-0001',
        studentName: 'أحمد علي',
        grade: '10',
        section: 'A',
        subject: 'arabic',
        term: 'midterm',
        score: 85,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-03-16',
        teacher: 'الأستاذ عمر حسن'
      },
      {
        id: 'RES-003',
        studentId: 'ST-2024-0001',
        studentName: 'أحمد علي',
        grade: '10',
        section: 'A',
        subject: 'english',
        term: 'midterm',
        score: 78,
        letterGrade: 'C',
        status: 'pass',
        examDate: '2024-03-17',
        teacher: 'الأستاذة فاطمة الزهراء'
      },
      {
        id: 'RES-004',
        studentId: 'ST-2024-0002',
        studentName: 'فاطمة حسن',
        grade: '10',
        section: 'A',
        subject: 'mathematics',
        term: 'midterm',
        score: 95,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-005',
        studentId: 'ST-2024-0002',
        studentName: 'فاطمة حسن',
        grade: '10',
        section: 'A',
        subject: 'science',
        term: 'midterm',
        score: 88,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-03-18',
        teacher: 'الدكتورة ليلى حسن'
      },
      {
        id: 'RES-006',
        studentId: 'ST-2024-0003',
        studentName: 'عمر كاظم',
        grade: '11',
        section: 'B',
        subject: 'mathematics',
        term: 'midterm',
        score: 72,
        letterGrade: 'C',
        status: 'pass',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-007',
        studentId: 'ST-2024-0003',
        studentName: 'عمر كاظم',
        grade: '11',
        section: 'B',
        subject: 'physics',
        term: 'midterm',
        score: 65,
        letterGrade: 'D',
        status: 'pass',
        examDate: '2024-03-19',
        teacher: 'الأستاذ بسام الراوي'
      },
      {
        id: 'RES-008',
        studentId: 'ST-2024-0004',
        studentName: 'ليلى يوسف',
        grade: '9',
        section: 'C',
        subject: 'mathematics',
        term: 'midterm',
        score: 98,
        letterGrade: 'A+',
        status: 'pass',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-009',
        studentId: 'ST-2024-0004',
        studentName: 'ليلى يوسف',
        grade: '9',
        section: 'C',
        subject: 'arabic',
        term: 'midterm',
        score: 94,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-16',
        teacher: 'الأستاذ عمر حسن'
      },
      {
        id: 'RES-010',
        studentId: 'ST-2024-0005',
        studentName: 'علي إبراهيم',
        grade: '10',
        section: 'A',
        subject: 'mathematics',
        term: 'midterm',
        score: 45,
        letterGrade: 'F',
        status: 'fail',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-011',
        studentId: 'ST-2024-0005',
        studentName: 'علي إبراهيم',
        grade: '10',
        section: 'A',
        subject: 'english',
        term: 'midterm',
        score: 52,
        letterGrade: 'D',
        status: 'pass',
        examDate: '2024-03-17',
        teacher: 'الأستاذة فاطمة الزهراء'
      },
      {
        id: 'RES-012',
        studentId: 'ST-2024-0006',
        studentName: 'زينب الراوي',
        grade: '11',
        section: 'B',
        subject: 'chemistry',
        term: 'midterm',
        score: 89,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-03-20',
        teacher: 'الدكتور خالد إبراهيم'
      },
      {
        id: 'RES-013',
        studentId: 'ST-2024-0006',
        studentName: 'زينب الراوي',
        grade: '11',
        section: 'B',
        subject: 'biology',
        term: 'midterm',
        score: 91,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-21',
        teacher: 'الدكتورة ليلى حسن'
      },
      {
        id: 'RES-014',
        studentId: 'ST-2024-0007',
        studentName: 'مهدي حسن',
        grade: '12',
        section: 'A',
        subject: 'mathematics',
        term: 'final',
        score: 87,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-06-10',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-015',
        studentId: 'ST-2024-0007',
        studentName: 'مهدي حسن',
        grade: '12',
        section: 'A',
        subject: 'physics',
        term: 'final',
        score: 82,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-06-11',
        teacher: 'الأستاذ بسام الراوي'
      },
      {
        id: 'RES-016',
        studentId: 'ST-2024-0008',
        studentName: 'نور محمد',
        grade: '8',
        section: 'B',
        subject: 'mathematics',
        term: 'midterm',
        score: 76,
        letterGrade: 'C',
        status: 'pass',
        examDate: '2024-03-15',
        teacher: 'الأستاذة سارة محمد'
      },
      {
        id: 'RES-017',
        studentId: 'ST-2024-0008',
        studentName: 'نور محمد',
        grade: '8',
        section: 'B',
        subject: 'islamic',
        term: 'midterm',
        score: 92,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-22',
        teacher: 'الشيخ أحمد يوسف'
      },
      {
        id: 'RES-018',
        studentId: 'ST-2024-0009',
        studentName: 'كريم الزهراء',
        grade: '9',
        section: 'C',
        subject: 'social',
        term: 'midterm',
        score: 84,
        letterGrade: 'B',
        status: 'pass',
        examDate: '2024-03-23',
        teacher: 'الأستاذ عمر حسن'
      },
      {
        id: 'RES-019',
        studentId: 'ST-2024-0010',
        studentName: 'هدى كاظم',
        grade: '10',
        section: 'A',
        subject: 'english',
        term: 'midterm',
        score: 96,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-17',
        teacher: 'الأستاذة فاطمة الزهراء'
      },
      {
        id: 'RES-020',
        studentId: 'ST-2024-0010',
        studentName: 'هدى كاظم',
        grade: '10',
        section: 'A',
        subject: 'science',
        term: 'midterm',
        score: 90,
        letterGrade: 'A',
        status: 'pass',
        examDate: '2024-03-18',
        teacher: 'الدكتورة ليلى حسن'
      }
    ];
  },

  getStats() {
    if (this._list.length === 0) {
      return { totalStudents: 0, averageScore: 0, passRate: 0, highestScore: 0 };
    }
    const uniqueStudents = [...new Set(this._list.map(r => r.studentId))];
    const totalStudents = uniqueStudents.length;
    const averageScore = Math.round(this._list.reduce((sum, r) => sum + r.score, 0) / this._list.length);
    const passCount = this._list.filter(r => r.status === 'pass').length;
    const passRate = Math.round((passCount / this._list.length) * 100);
    const highestScore = Math.max(...this._list.map(r => r.score));
    return { totalStudents, averageScore, passRate, highestScore };
  },

  getLetterGrade(score) {
    if (score >= 95) return 'A+';
    if (score >= 90) return 'A';
    if (score >= 85) return 'B+';
    if (score >= 80) return 'B';
    if (score >= 75) return 'C+';
    if (score >= 70) return 'C';
    if (score >= 65) return 'D';
    if (score >= 60) return 'D+';
    return 'F';
  },

  getStatus(score) {
    return score >= 60 ? 'pass' : 'fail';
  },

  getStudentResults(studentId) {
    return this._list.filter(r => r.studentId === studentId);
  },

  getStudentAverage(studentId) {
    const results = this.getStudentResults(studentId);
    if (results.length === 0) return 0;
    return Math.round(results.reduce((sum, r) => sum + r.score, 0) / results.length);
  }
};
