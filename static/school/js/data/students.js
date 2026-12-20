/* بيانات طلاب تجريبية — سياق مدرسة عراقية */
const StudentsData = {
  _seed: [
    { id: 'ST-2024-0847', name: 'فاطمة الزهراء حسن', nameAr: 'فاطمة الزهراء حسن', grade: '7', section: 'A', status: 'active', parent: 'حسن علي كاظم', phone: '0770 123 4567', enrolled: '2024-09-01', gender: 'F', dob: '2012-03-15', blood: 'O+', nationality: 'عراقي' },
    { id: 'ST-2024-0848', name: 'عمر كاظم محمود', nameAr: 'عمر كاظم محمود', grade: '9', section: 'B', status: 'active', parent: 'كاظم محمود صالح', phone: '0780 234 5678', enrolled: '2023-09-01', gender: 'M', dob: '2010-07-22', blood: 'A+', nationality: 'عراقي' },
    { id: 'ST-2024-0849', name: 'مريم سعد عبدالله', nameAr: 'مريم سعد عبدالله', grade: '5', section: 'A', status: 'active', parent: 'سعد عبدالله نوري', phone: '0750 345 6789', enrolled: '2024-09-01', gender: 'F', dob: '2014-11-08', blood: 'B+', nationality: 'عراقي' },
    { id: 'ST-2024-0850', name: 'أحمد يوسف إبراهيم', nameAr: 'أحمد يوسف إبراهيم', grade: '10', section: 'C', status: 'active', parent: 'يوسف إبراهيم جليل', phone: '0771 456 7890', enrolled: '2022-09-01', gender: 'M', dob: '2009-01-30', blood: 'AB+', nationality: 'عراقي' },
    { id: 'ST-2024-0851', name: 'زينب محمد رضا', nameAr: 'زينب محمد رضا', grade: '6', section: 'B', status: 'active', parent: 'محمد رضا جاسم', phone: '0781 567 8901', enrolled: '2023-09-01', gender: 'F', dob: '2013-05-12', blood: 'O-', nationality: 'عراقي' },
    { id: 'ST-2024-0852', name: 'علي حسين عبد', nameAr: 'علي حسين عبد', grade: '8', section: 'A', status: 'pending', parent: 'حسين عبد كريم', phone: '0751 678 9012', enrolled: '2025-01-15', gender: 'M', dob: '2011-09-03', blood: 'A-', nationality: 'عراقي' },
    { id: 'ST-2024-0853', name: 'نور قيس التميمي', nameAr: 'نور قيس التميمي', grade: '4', section: 'A', status: 'active', parent: 'قيس التميمي', phone: '0772 789 0123', enrolled: '2024-09-01', gender: 'F', dob: '2015-02-18', blood: 'B-', nationality: 'عراقي' },
    { id: 'ST-2024-0854', name: 'مصطفى رعد كاظم', nameAr: 'مصطفى رعد كاظم', grade: '11', section: 'B', status: 'active', parent: 'رعد كاظم العباس', phone: '0782 890 1234', enrolled: '2021-09-01', gender: 'M', dob: '2008-08-25', blood: 'O+', nationality: 'عراقي' },
    { id: 'ST-2023-0712', name: 'هدى سمير نجيب', nameAr: 'هدى سمير نجيب', grade: '3', section: 'C', status: 'withdrawn', parent: 'سمير نجيب فرج', phone: '0752 901 2345', enrolled: '2023-09-01', gender: 'F', dob: '2016-12-01', blood: 'A+', nationality: 'عراقي' },
    { id: 'ST-2024-0855', name: 'ياسر طه عبيد', nameAr: 'ياسر طه عبيد', grade: '12', section: 'A', status: 'active', parent: 'طه عبيد مهدي', phone: '0773 012 3456', enrolled: '2020-09-01', gender: 'M', dob: '2007-04-14', blood: 'B+', nationality: 'عراقي' },
    { id: 'ST-2024-0856', name: 'ساجدة كريم فليح', nameAr: 'ساجدة كريم فليح', grade: '7', section: 'B', status: 'active', parent: 'كريم فليح حسن', phone: '0783 123 4567', enrolled: '2024-09-01', gender: 'F', dob: '2012-06-20', blood: 'O+', nationality: 'عراقي' },
    { id: 'ST-2024-0857', name: 'حسن ليث جواد', nameAr: 'حسن ليث جواد', grade: '2', section: 'A', status: 'active', parent: 'ليث جواد سعيد', phone: '0753 234 5678', enrolled: '2024-09-01', gender: 'M', dob: '2017-10-09', blood: 'A+', nationality: 'عراقي' }
  ],

  list: [],

  admissions: [
    { id: 'ADM-101', name: 'رانية فاضل', nameAr: 'رانية فاضل', grade: '1', stage: 'new', date: '2025-07-10', parent: 'فاضل حسين', parentAr: 'فاضل حسين', phone: '0770 111 2222' },
    { id: 'ADM-102', name: 'كرار نبيل', nameAr: 'كرار نبيل', grade: '5', stage: 'new', date: '2025-07-11', parent: 'نبيل جاسم', parentAr: 'نبيل جاسم', phone: '0780 222 3333' },
    { id: 'ADM-103', name: 'لينا باسل', nameAr: 'لينا باسل', grade: '8', stage: 'review', date: '2025-07-08', parent: 'باسل أمين', parentAr: 'باسل أمين', phone: '0750 333 4444' },
    { id: 'ADM-104', name: 'ديار عمار', nameAr: 'ديار عمار', grade: '3', stage: 'review', date: '2025-07-09', parent: 'عمار صالح', parentAr: 'عمار صالح', phone: '0771 444 5555' },
    { id: 'ADM-105', name: 'تقى سمير', nameAr: 'تقى سمير', grade: '6', stage: 'interview', date: '2025-07-05', parent: 'سمير عادل', parentAr: 'سمير عادل', phone: '0781 555 6666' },
    { id: 'ADM-106', name: 'أمير ناصح', nameAr: 'أمير ناصح', grade: '9', stage: 'accepted', date: '2025-07-01', parent: 'ناصح طالب', parentAr: 'ناصح طالب', phone: '0751 666 7777' },
    { id: 'ADM-107', name: 'غدير وائل', nameAr: 'غدير وائل', grade: '4', stage: 'accepted', date: '2025-07-02', parent: 'وائل ماجد', parentAr: 'وائل ماجد', phone: '0772 777 8888' }
  ],

  init() {
    // مزامنة مع المخزن لتحميل البيانات المحفوظة
    this.list = Store.students.sync();
  },

  getById(id) {
    return this.list.find(s => s.id === id) || this.list[0];
  },

  displayName(student) {
    return I18n.isRTL() ? student.nameAr : student.name;
  }
};

/* جسر الخادم لصفحة الطلاب — القراءة والكتابة على جانغو عند الاتصال،
   ويبقى مخزن المتصفح للعمل دون خادم (file://). */
const StudentsApi = {
  _classes: null,

  async classes() {
    if (!this._classes) {
      const page = await Api.get('/api/classes/', { page_size: 100 });
      this._classes = page.results || [];
    }
    return this._classes;
  },

  async classId(grade, section) {
    if (!grade) return null;
    const list = await this.classes();
    const label = Utils.sectionLabel(section || '');
    const match = list.find(c => String(c.grade_number) === String(grade)
      && (c.section_name === label || c.section_name === section));
    return match ? match.id : null;
  },

  digits(phone) {
    return String(phone || '').replace(/\s+/g, '');
  },

  toView(row) {
    const info = row.class_info || {};
    return {
      apiId: row.id,
      id: row.code,
      nameAr: row.full_name,
      name: row.full_name,
      grade: info.grade_number ? String(info.grade_number) : '',
      section: info.section_name || '',
      status: row.status,
      parent: row.guardian_name || '',
      phone: row.primary_phone || (row.guardian_phones || [])[0] || '',
      dob: row.birth_date || '',
      blood: row.blood_group || '',
      nationalId: row.national_id || '',
      governorate: row.governorate || '',
      address: row.address || '',
      gender: row.gender || 'M',
      enrolled: row.enrolled_on || '',
      fromServer: true,
    };
  },

  toPayload(view) {
    return {
      full_name: view.nameAr,
      gender: view.gender || 'M',
      birth_date: view.dob || null,
      blood_group: view.blood || '',
      national_id: view.nationalId || '',
      governorate: view.governorate || '',
      address: view.address || '',
      primary_phone: this.digits(view.phone),
      status: view.status || 'active',
    };
  },

  /* وليّ الأمر: يُعاد استخدام المسجّل بالهاتف قبل إنشاء جديد — التكرار مرفوض على الخادم */
  async linkGuardian(studentId, parentName, phone) {
    const digits = this.digits(phone);
    if (!parentName || !digits) return null;
    const found = await Api.get('/api/guardians/', { phone: digits });
    let guardian = (found.results || [])[0];
    if (!guardian) {
      guardian = await Api.post('/api/guardians/',
        { full_name: parentName, relation: 'father', phone: digits });
    }
    const links = await Api.get('/api/student-guardians/', { student: studentId });
    const already = (links.results || []).some(l => l.guardian === guardian.id);
    if (already) return guardian;
    return Api.post('/api/student-guardians/',
      { student: studentId, guardian: guardian.id, is_primary: true });
  },

  async save(view, existing) {
    const payload = this.toPayload(view);
    payload.current_class = await this.classId(view.grade, view.section);
    const saved = existing?.apiId
      ? await Api.patch(`/api/students/${existing.apiId}/`, payload)
      : await Api.post('/api/students/', payload);
    let guardianError = null;
    try {
      await this.linkGuardian(saved.id, view.parent, view.phone);
    } catch (error) {
      guardianError = error;
    }
    return { row: saved, guardianError };
  }
};
