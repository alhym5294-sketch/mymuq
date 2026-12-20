/* بيانات الأنشطة — الرياضة والفنون والأنشطة اللاصفية */
const ActivitiesData = {
  _list: [],

  init() {
    const stored = Utils.storage.get('activities_data');
    if (stored && stored.length) {
      this._list = stored;
    } else {
      this._list = this._generateMockData();
      Utils.storage.set('activities_data', this._list);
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
      id: 'ACT-' + Date.now().toString(36).toUpperCase(),
      createdAt: new Date().toISOString(),
      ...item
    };
    this._list.unshift(newItem);
    Utils.storage.set('activities_data', this._list);
    return newItem;
  },

  update(id, updates) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list[idx] = { ...this._list[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set('activities_data', this._list);
      return this._list[idx];
    }
    return null;
  },

  delete(id) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list.splice(idx, 1);
      Utils.storage.set('activities_data', this._list);
      return true;
    }
    return false;
  },

  _generateMockData() {
    return [
      {
        id: 'ACT-001',
        name: 'فريق كرة القدم',
        nameAr: 'فريق كرة القدم',
        type: 'sports',
        instructor: 'المدرب علي كاظم',
        schedule: 'الأحد والثلاثاء والخميس - 3:00 مساءً',
        location: 'ملعب المدرسة',
        status: 'active',
        participants: 24,
        maxParticipants: 30,
        description: 'تدريب ومباريات فريق كرة القدم التنافسي'
      },
      {
        id: 'ACT-002',
        name: 'نادي كرة السلة',
        nameAr: 'نادي كرة السلة',
        type: 'sports',
        instructor: 'المدرب عمر حسن',
        schedule: 'الاثنين والأربعاء - 4:00 مساءً',
        location: 'الملعب الداخلي',
        status: 'active',
        participants: 18,
        maxParticipants: 20,
        description: 'تطوير مهارات كرة السلة وتدريب الفريق'
      },
      {
        id: 'ACT-003',
        name: 'الفن والرسم',
        nameAr: 'الفن والرسم',
        type: 'arts',
        instructor: 'الأستاذة فاطمة الزهراء',
        schedule: 'الثلاثاء والخميس - 2:00 مساءً',
        location: 'قاعة الفن',
        status: 'active',
        participants: 15,
        maxParticipants: 20,
        description: 'ورش الرسم والإبداع الفني'
      },
      {
        id: 'ACT-004',
        name: 'نادي الموسيقى',
        nameAr: 'نادي الموسيقى',
        type: 'arts',
        instructor: 'الأستاذ أحمد يوسف',
        schedule: 'الاثنين والأربعاء - 3:00 مساءً',
        location: 'قاعة الموسيقى',
        status: 'active',
        participants: 12,
        maxParticipants: 15,
        description: 'العزف على الآلات الموسيقية والتدريب على الكورال'
      },
      {
        id: 'ACT-005',
        name: 'نادي العلوم',
        nameAr: 'نادي العلوم',
        type: 'academic',
        instructor: 'د. ليلى حسن',
        schedule: 'الأربعاء - 2:00 مساءً',
        location: 'مختبر العلوم',
        status: 'active',
        participants: 20,
        maxParticipants: 25,
        description: 'التجارب والمشاريع العلمية'
      },
      {
        id: 'ACT-006',
        name: 'فريق المناظرات',
        nameAr: 'فريق المناظرات',
        type: 'academic',
        instructor: 'الأستاذة سارة محمد',
        schedule: 'الجمعة - 10:00 صباحاً',
        location: 'قاعة المؤتمرات',
        status: 'active',
        participants: 16,
        maxParticipants: 20,
        description: 'مسابقات الخطابة والمناظرات'
      },
      {
        id: 'ACT-007',
        name: 'نادي المسرح',
        nameAr: 'نادي المسرح',
        type: 'arts',
        instructor: 'الأستاذ بسام الراوي',
        schedule: 'الثلاثاء والخميس - 3:00 مساءً',
        location: 'القاعة الكبرى',
        status: 'upcoming',
        participants: 0,
        maxParticipants: 25,
        description: 'العروض المسرحية وورش التمثيل'
      },
      {
        id: 'ACT-008',
        name: 'دروس السباحة',
        nameAr: 'دروس السباحة',
        type: 'sports',
        instructor: 'المدرب خالد إبراهيم',
        schedule: 'السبت - 9:00 صباحاً',
        location: 'مسبح المدرسة',
        status: 'active',
        participants: 22,
        maxParticipants: 25,
        description: 'دروس السباحة لجميع المستويات'
      },
      {
        id: 'ACT-009',
        name: 'نادي الشطرنج',
        nameAr: 'نادي الشطرنج',
        type: 'academic',
        instructor: 'الأستاذ عمر خالد',
        schedule: 'الاثنين - 3:00 مساءً',
        location: 'المكتبة',
        status: 'active',
        participants: 14,
        maxParticipants: 20,
        description: 'استراتيجيات الشطرنج والبطولات'
      },
      {
        id: 'ACT-010',
        name: 'الخدمة المجتمعية',
        nameAr: 'الخدمة المجتمعية',
        type: 'social',
        instructor: 'الأستاذة ليلى حسن',
        schedule: 'الجمعة - 11:00 صباحاً',
        location: 'أماكن متنوعة',
        status: 'active',
        participants: 30,
        maxParticipants: 40,
        description: 'أنشطة تطوعية ومشاريع مجتمعية'
      },
      {
        id: 'ACT-011',
        name: 'نادي التصوير',
        nameAr: 'نادي التصوير',
        type: 'arts',
        instructor: 'الأستاذ علي كاظم',
        schedule: 'الخميس - 2:00 مساءً',
        location: 'قاعة الفن',
        status: 'upcoming',
        participants: 0,
        maxParticipants: 15,
        description: 'التصوير الرقمي وتحرير الصور'
      },
      {
        id: 'ACT-012',
        name: 'اليوم الرياضي السنوي',
        nameAr: 'اليوم الرياضي السنوي',
        type: 'sports',
        instructor: 'جميع المدربين',
        schedule: '15 مارس 2024 - طوال اليوم',
        location: 'ملعب المدرسة',
        status: 'completed',
        participants: 350,
        maxParticipants: 400,
        description: 'منافسات رياضية سنوية وحفل توزيع الجوائز'
      }
    ];
  },

  getStats() {
    return {
      total: this._list.length,
      sports: this._list.filter(item => item.type === 'sports').length,
      arts: this._list.filter(item => item.type === 'arts').length,
      participants: this._list.reduce((sum, item) => sum + (item.participants || 0), 0)
    };
  },

  getParticipants(activityId) {
    const activity = this.getById(activityId);
    if (!activity) return [];
    const stored = Utils.storage.get(`activity_${activityId}_participants`) || [];
    return stored;
  },

  addParticipant(activityId, studentId, studentName) {
    const activity = this.getById(activityId);
    if (!activity) return false;
    if (activity.participants >= activity.maxParticipants) {
      return { success: false, message: 'النشاط مكتمل العدد' };
    }
    const participants = this.getParticipants(activityId);
    if (participants.find(p => p.studentId === studentId)) {
      return { success: false, message: 'الطالب مسجّل بالفعل' };
    }
    participants.push({
      studentId,
      studentName,
      joinedAt: new Date().toISOString()
    });
    Utils.storage.set(`activity_${activityId}_participants`, participants);
    this.update(activityId, { participants: participants.length });
    return { success: true };
  },

  removeParticipant(activityId, studentId) {
    const activity = this.getById(activityId);
    if (!activity) return false;
    const participants = this.getParticipants(activityId);
    const idx = participants.findIndex(p => p.studentId === studentId);
    if (idx !== -1) {
      participants.splice(idx, 1);
      Utils.storage.set(`activity_${activityId}_participants`, participants);
      this.update(activityId, { participants: participants.length });
      return true;
    }
    return false;
  },

  // جدولة التدريبات
  getSchedules(activityId) {
    const stored = Utils.storage.get(`activity_${activityId}_schedules`) || [];
    return stored;
  },

  addSchedule(activityId, schedule) {
    const schedules = this.getSchedules(activityId);
    const newSchedule = {
      id: 'SCH-' + Date.now().toString(36).toUpperCase(),
      ...schedule,
      createdAt: new Date().toISOString()
    };
    schedules.push(newSchedule);
    Utils.storage.set(`activity_${activityId}_schedules`, schedules);
    return newSchedule;
  },

  updateSchedule(activityId, scheduleId, updates) {
    const schedules = this.getSchedules(activityId);
    const idx = schedules.findIndex(s => s.id === scheduleId);
    if (idx !== -1) {
      schedules[idx] = { ...schedules[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set(`activity_${activityId}_schedules`, schedules);
      return schedules[idx];
    }
    return null;
  },

  deleteSchedule(activityId, scheduleId) {
    const schedules = this.getSchedules(activityId);
    const idx = schedules.findIndex(s => s.id === scheduleId);
    if (idx !== -1) {
      schedules.splice(idx, 1);
      Utils.storage.set(`activity_${activityId}_schedules`, schedules);
      return true;
    }
    return false;
  },

  // متابعة الحضور
  getAttendance(activityId, scheduleId) {
    const stored = Utils.storage.get(`activity_${activityId}_schedule_${scheduleId}_attendance`) || [];
    return stored;
  },

  markAttendance(activityId, scheduleId, attendanceData) {
    const attendance = this.getAttendance(activityId, scheduleId);
    const existingIdx = attendance.findIndex(a => a.date === attendanceData.date);

    if (existingIdx !== -1) {
      attendance[existingIdx] = { ...attendance[existingIdx], ...attendanceData, updatedAt: new Date().toISOString() };
    } else {
      attendance.push({
        id: 'ATT-' + Date.now().toString(36).toUpperCase(),
        ...attendanceData,
        createdAt: new Date().toISOString()
      });
    }

    Utils.storage.set(`activity_${activityId}_schedule_${scheduleId}_attendance`, attendance);
    return attendance;
  },

  getAttendanceSummary(activityId) {
    const activity = this.getById(activityId);
    if (!activity) return { total: 0, present: 0, absent: 0, rate: 0 };

    const schedules = this.getSchedules(activityId);
    let totalSessions = 0;
    let totalPresent = 0;
    let totalAbsent = 0;

    schedules.forEach(schedule => {
      const attendance = this.getAttendance(activityId, schedule.id);
      attendance.forEach(session => {
        totalSessions++;
        totalPresent += session.presentCount || 0;
        totalAbsent += session.absentCount || 0;
      });
    });

    const rate = totalSessions > 0 ? ((totalPresent / (totalPresent + totalAbsent)) * 100).toFixed(1) : 0;

    return {
      total: totalSessions,
      present: totalPresent,
      absent: totalAbsent,
      rate: parseFloat(rate)
    };
  }
};
