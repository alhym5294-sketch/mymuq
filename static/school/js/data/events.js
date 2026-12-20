/* بيانات الفعاليات والأنشطة — بيانات تجريبية لفعاليات المدرسة */

const EventsData = {
  events: [
    {
      id: 1,
      name: 'اليوم الرياضي السنوي',
      type: 'sports',
      date: '2024-11-20',
      endDate: '2024-11-20',
      location: 'ملعب المدرسة',
      description: 'مسابقة رياضية سنوية تشمل ألعاب المضمار والملعب والرياضات الجماعية وحفل توزيع الجوائز.',
      registered: 245,
      capacity: 300,
      status: 'upcoming',
      organizer: 'قسم التربية الرياضية',
      image: null
    },
    {
      id: 2,
      name: 'معرض العلوم 2024',
      type: 'academic',
      date: '2024-11-25',
      endDate: '2024-11-26',
      location: 'القاعة الكبرى',
      description: 'يعرض الطلاب مشاريعهم وتجاربهم العلمية، والمعرض مفتوح للزوار وأولياء الأمور.',
      registered: 89,
      capacity: 150,
      status: 'upcoming',
      organizer: 'قسم العلوم',
      image: null
    },
    {
      id: 3,
      name: 'المهرجان الثقافي',
      type: 'cultural',
      date: '2024-12-10',
      endDate: '2024-12-12',
      location: 'قاعة المدرسة الكبرى',
      description: 'احتفال ثقافي على مدى ثلاثة أيام بالفنون والموسيقى والعروض الطلابية.',
      registered: 180,
      capacity: 400,
      status: 'upcoming',
      organizer: 'قسم الفنون',
      image: null
    },
    {
      id: 4,
      name: 'اجتماع مجلس الآباء والمعلمين',
      type: 'social',
      date: '2024-11-15',
      endDate: '2024-11-15',
      location: 'الصفوف الدراسية',
      description: 'اجتماعات ربع سنوية بين أولياء الأمور والمعلمين لمناقشة تقدم الطلاب.',
      registered: 320,
      capacity: 500,
      status: 'upcoming',
      organizer: 'الإدارة المدرسية',
      image: null
    },
    {
      id: 5,
      name: 'الامتحانات النصفية',
      type: 'academic',
      date: '2024-11-01',
      endDate: '2024-11-10',
      location: 'الصفوف الدراسية',
      description: 'فترة الامتحانات النصفية لجميع المراحل الدراسية.',
      registered: 1347,
      capacity: 1347,
      status: 'completed',
      organizer: 'الشؤون الأكاديمية',
      image: null
    },
    {
      id: 6,
      name: 'بطولة كرة السلة',
      type: 'sports',
      date: '2024-10-15',
      endDate: '2024-10-18',
      location: 'الصالة الرياضية',
      description: 'منافسة كرة سلة بين الصفوف.',
      registered: 120,
      capacity: 150,
      status: 'completed',
      organizer: 'قسم التربية الرياضية',
      image: null
    }
  ],

  activities: [
    {
      id: 1,
      name: 'نادي كرة القدم',
      type: 'sports',
      instructor: 'المدرب أحمد',
      schedule: 'الاثنين والأربعاء والجمعة - 3:00 مساءً',
      participants: 25,
      capacity: 30,
      status: 'active',
      description: 'تدريب وتمارين لفريق كرة القدم المدرسي.'
    },
    {
      id: 2,
      name: 'نادي الموسيقى',
      type: 'cultural',
      instructor: 'الأستاذة ليلى',
      schedule: 'الثلاثاء والخميس - 2:30 مساءً',
      participants: 18,
      capacity: 25,
      status: 'active',
      description: 'تعلّم العزف على الآلات الموسيقية والمشاركة في العروض.'
    },
    {
      id: 3,
      name: 'نادي الروبوت',
      type: 'academic',
      instructor: 'الأستاذ عمر',
      schedule: 'الأربعاء - 3:30 مساءً',
      participants: 15,
      capacity: 20,
      status: 'active',
      description: 'بناء الروبوتات وبرمجتها للمسابقات.'
    },
    {
      id: 4,
      name: 'نادي الفن',
      type: 'cultural',
      instructor: 'الأستاذة فاطمة',
      schedule: 'الاثنين والجمعة - 2:00 مساءً',
      participants: 22,
      capacity: 30,
      status: 'active',
      description: 'استكشاف مختلف أشكال الفنون والتقنيات.'
    },
    {
      id: 5,
      name: 'نادي المناظرات',
      type: 'academic',
      instructor: 'الأستاذ علي',
      schedule: 'الخميس - 3:00 مساءً',
      participants: 12,
      capacity: 20,
      status: 'active',
      description: 'تنمية مهارات الخطابة والإقناع.'
    }
  ],

  getEvents() {
    return this.events;
  },

  getActivities() {
    return this.activities;
  },

  getEventById(id) {
    return this.events.find(e => e.id === id);
  },

  getActivityById(id) {
    return this.activities.find(a => a.id === id);
  },

  getUpcomingEvents() {
    const today = new Date().toISOString().split('T')[0];
    return this.events.filter(e => e.date >= today && e.status !== 'cancelled');
  },

  getPastEvents() {
    const today = new Date().toISOString().split('T')[0];
    return this.events.filter(e => e.date < today || e.status === 'completed');
  },

  getEventsByType(type) {
    return this.events.filter(e => e.type === type);
  },

  createEvent(eventData) {
    const newEvent = {
      id: this.events.length + 1,
      ...eventData,
      registered: 0,
      status: 'upcoming'
    };
    this.events.push(newEvent);
    return newEvent;
  },

  updateEvent(id, updates) {
    const event = this.events.find(e => e.id === id);
    if (event) {
      Object.assign(event, updates);
      return event;
    }
    return null;
  },

  deleteEvent(id) {
    const index = this.events.findIndex(e => e.id === id);
    if (index > -1) {
      this.events.splice(index, 1);
      return true;
    }
    return false;
  },

  registerForEvent(eventId, count = 1) {
    const event = this.events.find(e => e.id === eventId);
    if (event && event.registered + count <= event.capacity) {
      event.registered += count;
      return true;
    }
    return false;
  },

  createActivity(activityData) {
    const newActivity = {
      id: this.activities.length + 1,
      ...activityData,
      participants: 0,
      status: 'active'
    };
    this.activities.push(newActivity);
    return newActivity;
  },

  getStats() {
    const today = new Date();
    const currentMonth = today.getMonth();
    const currentYear = today.getFullYear();

    const totalEvents = this.events.length;
    const upcomingEvents = this.getUpcomingEvents().length;
    const totalRegistered = this.events.reduce((sum, e) => sum + e.registered, 0);
    const thisMonthEvents = this.events.filter(e => {
      const eventDate = new Date(e.date);
      return eventDate.getMonth() === currentMonth && eventDate.getFullYear() === currentYear;
    }).length;

    return {
      total: totalEvents,
      upcoming: upcomingEvents,
      registered: totalRegistered,
      month: thisMonthEvents
    };
  }
};
