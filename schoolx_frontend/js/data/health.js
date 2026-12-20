/* بيانات الصحة المدرسية */
const HealthData = {
  visits: [],
  records: [],
  vaccinations: [],
  medications: [],

  init() {
    this.visits = Store.healthVisits.sync() || this._seedVisits();
    this.records = Store.healthRecords.sync() || this._seedRecords();
    this.vaccinations = Store.healthVaccinations.sync() || this._seedVaccinations();
    this.medications = Store.healthMedications.sync() || this._seedMedications();
  },

  _seedVisits() {
    return [
      {
        id: 'VIS-001',
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        type: 'routine',
        reason: 'routineCheckup',
        diagnosis: 'طبيعي',
        symptoms: 'لا شيء',
        treatment: 'إتمام الفحص العام',
        visitDate: '2025-01-10',
        nurse: 'ممرضة المدرسة',
        notes: 'جميع العلامات الحيوية طبيعية',
        followUp: '2025-07-10'
      },
      {
        id: 'VIS-002',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        type: 'illness',
        reason: 'illness',
        diagnosis: 'حمى خفيفة',
        symptoms: 'حمى وصداع',
        treatment: 'راحة وعلاج دوائي',
        visitDate: '2025-01-12',
        nurse: 'ممرضة المدرسة',
        notes: 'تم إبلاغ أولياء الأمور',
        followUp: '2025-01-14'
      },
      {
        id: 'VIS-003',
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        type: 'injury',
        reason: 'injury',
        diagnosis: 'التواء بسيط',
        symptoms: 'ألم في الكاحل أثناء الحصة الرياضية',
        treatment: 'كمادات ثلج وراحة',
        visitDate: '2025-01-08',
        nurse: 'ممرضة المدرسة',
        notes: 'إصابة رياضية',
        followUp: '2025-01-15'
      }
    ];
  },

  _seedRecords() {
    return [
      {
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        bloodType: 'O+',
        allergies: 'حبوب اللقاح (خفيف)',
        conditions: 'None',
        emergencyContact: 'حسن علي كاظم - 0770 123 4567',
        lastCheckup: '2025-01-10',
        height: '145 سم',
        weight: '38 كغ',
        bmi: '18.1',
        vision: 'طبيعي',
        hearing: 'طبيعي',
        dental: 'جيد',
        hasAlerts: true
      },
      {
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        bloodType: 'A+',
        allergies: 'None',
        conditions: 'ربو (خفيف)',
        emergencyContact: 'كاظم محمود صالح - 0780 234 5678',
        lastCheckup: '2025-01-12',
        height: '162 سم',
        weight: '55 كغ',
        bmi: '20.9',
        vision: 'طبيعي',
        hearing: 'طبيعي',
        dental: 'جيد',
        hasAlerts: true
      },
      {
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        bloodType: 'AB+',
        allergies: 'None',
        conditions: 'None',
        emergencyContact: 'يوسف إبراهيم جليل - 0771 456 7890',
        lastCheckup: '2025-01-08',
        height: '170 سم',
        weight: '65 كغ',
        bmi: '22.5',
        vision: 'طبيعي',
        hearing: 'طبيعي',
        dental: 'جيد',
        hasAlerts: false
      }
    ];
  },

  _seedVaccinations() {
    return [
      {
        id: 'VAC-001',
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        vaccine: 'الكزاز',
        dose: 'جرعة منشطة',
        administeredDate: '2024-09-01',
        nextDose: '2025-09-01',
        status: 'complete'
      },
      {
        id: 'VAC-002',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        vaccine: 'التهاب الكبد ب',
        dose: 'الثانية',
        administeredDate: '2024-10-15',
        nextDose: '2025-04-15',
        status: 'due'
      },
      {
        id: 'VAC-003',
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        vaccine: 'الحصبة والنكاف والحصبة الألمانية',
        dose: 'الثانية',
        administeredDate: '2024-08-20',
        nextDose: '2025-08-20',
        status: 'complete'
      }
    ];
  },

  _seedMedications() {
    return [
      {
        id: 'MED-001',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        medication: 'الباراسيتامول',
        dosage: '500 ملغ',
        frequency: 'عند الحاجة',
        startDate: '2025-01-12',
        endDate: '2025-01-14',
        prescribedBy: 'ممرضة المدرسة',
        type: 'prescribed',
        notes: 'لخفض الحرارة'
      },
      {
        id: 'MED-002',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        medication: 'بخاخ (فنتولين)',
        dosage: 'رشتان',
        frequency: 'عند الحاجة',
        startDate: '2024-09-01',
        endDate: 'مستمر',
        prescribedBy: 'د. أحمد',
        type: 'prescribed',
        notes: 'لعلاج الربو'
      }
    ];
  },

  addVisit(visit) {
    visit.id = `VIS-${Date.now()}`;
    this.visits.push(visit);
    Store.healthVisits.save(this.visits);
    return visit;
  },

  addRecord(record) {
    this.records.push(record);
    Store.healthRecords.save(this.records);
    return record;
  },

  addVaccination(vaccination) {
    vaccination.id = `VAC-${Date.now()}`;
    this.vaccinations.push(vaccination);
    Store.healthVaccinations.save(this.vaccinations);
    return vaccination;
  },

  addMedication(medication) {
    medication.id = `MED-${Date.now()}`;
    this.medications.push(medication);
    Store.healthMedications.save(this.medications);
    return medication;
  },

  getVisitsByStudent(studentId) {
    return this.visits.filter(v => v.studentId === studentId);
  },

  getRecordByStudent(studentId) {
    return this.records.find(r => r.studentId === studentId);
  },

  getVaccinationsByStudent(studentId) {
    return this.vaccinations.filter(v => v.studentId === studentId);
  },

  getMedicationsByStudent(studentId) {
    return this.medications.filter(m => m.studentId === studentId);
  },

  getStats() {
    const now = new Date();
    const thisMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
    
    return {
      totalStudents: this.records.length,
      visitsThisMonth: this.visits.filter(v => v.visitDate.startsWith(thisMonth)).length,
      medicalAlerts: this.records.filter(r => r.hasAlerts).length,
      vaccinationsDue: this.vaccinations.filter(v => v.status === 'due' || v.status === 'overdue').length
    };
  }
};
