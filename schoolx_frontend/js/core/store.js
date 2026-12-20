/* مخزن البيانات — حفظ محلي إلى حين ربط واجهة جانغو، بنمط يشابه عميل REST مستقبلاً */
const Store = {
  KEYS: {
    students: 'students_list',
    teachers: 'teachers_list',
    admissions: 'admissions_list',
    behaviorIncidents: 'behavior_incidents',
    behaviorPoints: 'behavior_points',
    behaviorCertificates: 'behavior_certificates',
    behaviorNotifications: 'behavior_notifications',
    healthVisits: 'health_visits',
    healthRecords: 'health_records',
    healthVaccinations: 'health_vaccinations',
    healthMedications: 'health_medications'
  },

  _load(key, fallback) {
    const saved = Utils.storage.get(key);
    if (Array.isArray(saved) && saved.length) return saved;
    Utils.storage.set(key, fallback);
    return [...fallback];
  },

  _save(key, list) {
    Utils.storage.set(key, list);
    return list;
  },

  students: {
    all() {
      return Store._load(Store.KEYS.students, StudentsData._seed || StudentsData.list);
    },
    sync() {
      StudentsData.list = Store.students.all();
      return StudentsData.list;
    },
    create(payload) {
      const list = Store.students.all();
      const year = new Date().getFullYear();
      const seq = String(list.length + 900).padStart(4, '0');
      const record = {
        id: payload.id || `ST-${year}-${seq}`,
        name: payload.name || payload.nameAr || '',
        nameAr: payload.nameAr || payload.name || '',
        grade: String(payload.grade),
        section: payload.section || 'A',
        status: payload.status || 'active',
        parent: payload.parent || '',
        parentAr: payload.parentAr || payload.parent || '',
        phone: Store.normalizeIraqiPhone(payload.phone),
        enrolled: payload.enrolled || new Date().toISOString().slice(0, 10),
        gender: payload.gender || 'M',
        dob: payload.dob || '',
        blood: payload.blood || '',
        nationality: payload.nationality || 'Iraqi',
        nationalId: payload.nationalId || '',
        governorate: payload.governorate || 'Baghdad',
        address: payload.address || ''
      };
      list.unshift(record);
      Store._save(Store.KEYS.students, list);
      StudentsData.list = list;
      return record;
    },
    update(id, patch) {
      const list = Store.students.all();
      const i = list.findIndex(s => s.id === id);
      if (i < 0) return null;
      list[i] = { ...list[i], ...patch, phone: patch.phone ? Store.normalizeIraqiPhone(patch.phone) : list[i].phone };
      Store._save(Store.KEYS.students, list);
      StudentsData.list = list;
      return list[i];
    },
    remove(id) {
      const list = Store.students.all().filter(s => s.id !== id);
      Store._save(Store.KEYS.students, list);
      StudentsData.list = list;
      return true;
    }
  },

  teachers: {
    all() {
      return Store._load(Store.KEYS.teachers, TeachersData._seed || TeachersData.list);
    },
    sync() {
      TeachersData.list = Store.teachers.all();
      return TeachersData.list;
    },
    create(payload) {
      const list = Store.teachers.all();
      const seq = String(100 + list.length + 1);
      const record = {
        id: payload.id || `T-${seq}`,
        name: payload.name || payload.nameAr || '',
        nameAr: payload.nameAr || payload.name || '',
        subject: payload.subject || '',
        subjectAr: payload.subjectAr || payload.subject || '',
        phone: Store.normalizeIraqiPhone(payload.phone),
        email: payload.email || '',
        status: payload.status || 'active',
        years: Number(payload.years) || 0,
        attendance: 100,
        performance: 4.0
      };
      list.unshift(record);
      Store._save(Store.KEYS.teachers, list);
      TeachersData.list = list;
      return record;
    },
    update(id, patch) {
      const list = Store.teachers.all();
      const i = list.findIndex(t => t.id === id);
      if (i < 0) return null;
      list[i] = { ...list[i], ...patch, phone: patch.phone ? Store.normalizeIraqiPhone(patch.phone) : list[i].phone };
      Store._save(Store.KEYS.teachers, list);
      TeachersData.list = list;
      return list[i];
    },
    remove(id) {
      const list = Store.teachers.all().filter(t => t.id !== id);
      Store._save(Store.KEYS.teachers, list);
      TeachersData.list = list;
      return true;
    }
  },

  behaviorIncidents: {
    all() {
      return Store._load(Store.KEYS.behaviorIncidents, BehaviorData._seedIncidents());
    },
    sync() {
      BehaviorData.incidents = Store.behaviorIncidents.all();
      return BehaviorData.incidents;
    },
    save(list) {
      return Store._save(Store.KEYS.behaviorIncidents, list);
    }
  },

  behaviorPoints: {
    all() {
      return Store._load(Store.KEYS.behaviorPoints, BehaviorData._seedPoints());
    },
    sync() {
      BehaviorData.points = Store.behaviorPoints.all();
      return BehaviorData.points;
    },
    save(list) {
      return Store._save(Store.KEYS.behaviorPoints, list);
    }
  },

  behaviorCertificates: {
    all() {
      return Store._load(Store.KEYS.behaviorCertificates, BehaviorData._seedCertificates());
    },
    sync() {
      BehaviorData.certificates = Store.behaviorCertificates.all();
      return BehaviorData.certificates;
    },
    save(list) {
      return Store._save(Store.KEYS.behaviorCertificates, list);
    }
  },

  behaviorNotifications: {
    all() {
      return Store._load(Store.KEYS.behaviorNotifications, BehaviorData._seedNotifications());
    },
    sync() {
      BehaviorData.notifications = Store.behaviorNotifications.all();
      return BehaviorData.notifications;
    },
    save(list) {
      return Store._save(Store.KEYS.behaviorNotifications, list);
    }
  },

  healthVisits: {
    all() {
      return Store._load(Store.KEYS.healthVisits, HealthData._seedVisits());
    },
    sync() {
      HealthData.visits = Store.healthVisits.all();
      return HealthData.visits;
    },
    save(list) {
      return Store._save(Store.KEYS.healthVisits, list);
    }
  },

  healthRecords: {
    all() {
      return Store._load(Store.KEYS.healthRecords, HealthData._seedRecords());
    },
    sync() {
      HealthData.records = Store.healthRecords.all();
      return HealthData.records;
    },
    save(list) {
      return Store._save(Store.KEYS.healthRecords, list);
    }
  },

  healthVaccinations: {
    all() {
      return Store._load(Store.KEYS.healthVaccinations, HealthData._seedVaccinations());
    },
    sync() {
      HealthData.vaccinations = Store.healthVaccinations.all();
      return HealthData.vaccinations;
    },
    save(list) {
      return Store._save(Store.KEYS.healthVaccinations, list);
    }
  },

  healthMedications: {
    all() {
      return Store._load(Store.KEYS.healthMedications, HealthData._seedMedications());
    },
    sync() {
      HealthData.medications = Store.healthMedications.all();
      return HealthData.medications;
    },
    save(list) {
      return Store._save(Store.KEYS.healthMedications, list);
    }
  },

  /* رقم الهاتف العراقي: 07[3-9]X XXX XXXX */
  normalizeIraqiPhone(raw) {
    if (!raw) return '';
    const digits = String(raw).replace(/\D/g, '');
    if (digits.length === 11 && digits.startsWith('07')) {
      return `${digits.slice(0, 4)} ${digits.slice(4, 7)} ${digits.slice(7)}`;
    }
    return String(raw).replace(/[&<>"']/g, '').trim();
  },

  isValidIraqiPhone(raw) {
    const digits = String(raw || '').replace(/\D/g, '');
    return /^07[3-9]\d{8}$/.test(digits);
  },

  IRAQ_GOVERNORATES: [
    'بغداد',
    'البصرة',
    'نينوى',
    'أربيل',
    'النجف',
    'كربلاء',
    'كركوك',
    'ديالى',
    'الأنبار',
    'واسط',
    'ميسان',
    'المثنى',
    'ذي قار',
    'القادسية',
    'بابل',
    'صلاح الدين',
    'دهوك',
    'السليمانية'
  ],

  SUBJECTS: [
    'الرياضيات',
    'اللغة العربية',
    'اللغة الإنجليزية',
    'العلوم',
    'الفيزياء',
    'الكيمياء',
    'الأحياء',
    'التربية الإسلامية',
    'الاجتماعيات',
    'الحاسوب',
    'التربية الفنية',
    'التربية الرياضية'
  ]
};
