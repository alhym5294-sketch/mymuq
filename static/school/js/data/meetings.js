/* إدارة بيانات الاجتماعات */
const MeetingsData = {
  _storageKey: 'school_erp_meetings',

  getMeetings() {
    const data = Utils.storage.get(this._storageKey);
    if (data && data.length > 0) return data;

    const sampleMeetings = [
      {
        id: 'MT-001',
        title: 'الاجتماع الشهري للملاك التدريسي',
        date: '2024-10-20',
        time: '14:00',
        duration: 60,
        location: 'قاعة الاجتماعات أ',
        type: 'staff',
        attendees: ['جميع الموظفين'],
        agenda: 'مراجعة الأداء الشهري والفعاليات القادمة',
        notes: '',
        status: 'upcoming',
        createdBy: 'admin@school.iq',
        createdAt: '2024-10-01'
      },
      {
        id: 'MT-002',
        title: 'لقاء أولياء الأمور والمعلمين - الصف العاشر',
        date: '2024-10-25',
        time: '10:00',
        duration: 120,
        location: 'القاعة الرئيسية',
        type: 'parent',
        attendees: ['أولياء أمور الصف العاشر', 'معلمو الصف العاشر'],
        agenda: 'مناقشة تقدم الطلاب والأداء الأكاديمي',
        notes: '',
        status: 'upcoming',
        createdBy: 'admin@school.iq',
        createdAt: '2024-10-05'
      },
      {
        id: 'MT-003',
        title: 'اجتماع رؤساء الأقسام',
        date: '2024-10-01',
        time: '09:00',
        duration: 90,
        location: 'قاعة الاجتماعات ب',
        type: 'staff',
        attendees: ['رؤساء الأقسام'],
        agenda: 'التخطيط الربعي ومراجعة الميزانية',
        notes: 'اكتمل بنجاح',
        status: 'completed',
        createdBy: 'admin@school.iq',
        createdAt: '2024-09-15'
      }
    ];

    Utils.storage.set(this._storageKey, sampleMeetings);
    return sampleMeetings;
  },

  saveMeetings(meetings) {
    Utils.storage.set(this._storageKey, meetings);
  },

  addMeeting(meeting) {
    const meetings = this.getMeetings();
    const newMeeting = {
      ...meeting,
      id: `MT-${String(meetings.length + 1).padStart(3, '0')}`,
      status: 'upcoming',
      createdBy: Utils.storage.get('auth')?.email || 'admin',
      createdAt: new Date().toISOString().split('T')[0]
    };
    meetings.push(newMeeting);
    this.saveMeetings(meetings);
    return newMeeting;
  },

  updateMeeting(id, updates) {
    const meetings = this.getMeetings();
    const index = meetings.findIndex(m => m.id === id);
    if (index !== -1) {
      meetings[index] = { ...meetings[index], ...updates };
      this.saveMeetings(meetings);
      return meetings[index];
    }
    return null;
  },

  deleteMeeting(id) {
    const meetings = this.getMeetings();
    const filtered = meetings.filter(m => m.id !== id);
    this.saveMeetings(filtered);
    return filtered.length !== meetings.length;
  },

  getStats() {
    const meetings = this.getMeetings();
    const today = new Date().toISOString().split('T')[0];
    return {
      total: meetings.length,
      upcoming: meetings.filter(m => m.date >= today && m.status === 'upcoming').length,
      past: meetings.filter(m => m.date < today || m.status === 'completed').length,
      cancelled: meetings.filter(m => m.status === 'cancelled').length
    };
  }
};
