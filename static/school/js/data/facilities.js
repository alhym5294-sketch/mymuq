/* بيانات المختبرات والمرافق — بيانات تجريبية للمرافق والصيانة */

const FacilitiesData = {
  facilities: [
    {
      id: 1,
      name: 'مختبر الفيزياء',
      type: 'lab',
      capacity: 30,
      location: 'المبنى أ، الطابق الثاني',
      status: 'available',
      lastMaintenance: '2024-10-15',
      nextMaintenance: '2024-12-15',
      equipment: ['مجاهر', 'أنابيب اختبار', 'مصابيح بنزن', 'موازين'],
      supervisor: 'د. أحمد حسن'
    },
    {
      id: 2,
      name: 'مختبر الكيمياء',
      type: 'lab',
      capacity: 25,
      location: 'المبنى أ، الطابق الثاني',
      status: 'maintenance',
      lastMaintenance: '2024-09-20',
      nextMaintenance: '2024-11-10',
      equipment: ['خزائن سحب الأبخرة', 'تخزين المواد الكيميائية', 'معدات السلامة'],
      supervisor: 'الأستاذة سارة محمد'
    },
    {
      id: 3,
      name: 'مختبر الحاسوب 1',
      type: 'lab',
      capacity: 40,
      location: 'المبنى ب، الطابق الأول',
      status: 'available',
      lastMaintenance: '2024-10-25',
      nextMaintenance: '2025-01-25',
      equipment: ['أجهزة حاسوب', 'جهاز عرض', 'سبورة'],
      supervisor: 'الأستاذ عمر خالد'
    },
    {
      id: 4,
      name: 'مختبر الأحياء',
      type: 'lab',
      capacity: 30,
      location: 'المبنى أ، الطابق الثالث',
      status: 'available',
      lastMaintenance: '2024-10-10',
      nextMaintenance: '2024-12-10',
      equipment: ['أدوات تشريح', 'عيّنات', 'مجاهر'],
      supervisor: 'د. فاطمة الزهراء'
    },
    {
      id: 5,
      name: 'قاعة الصف 101',
      type: 'classroom',
      capacity: 35,
      location: 'المبنى ج، الطابق الأول',
      status: 'occupied',
      lastMaintenance: '2024-10-01',
      nextMaintenance: '2024-12-01',
      equipment: ['جهاز عرض', 'سبورة', 'مقاعد'],
      supervisor: 'الإدارة'
    },
    {
      id: 6,
      name: 'قاعة الصف 102',
      type: 'classroom',
      capacity: 35,
      location: 'المبنى ج، الطابق الأول',
      status: 'available',
      lastMaintenance: '2024-10-01',
      nextMaintenance: '2024-12-01',
      equipment: ['جهاز عرض', 'سبورة', 'مقاعد'],
      supervisor: 'الإدارة'
    },
    {
      id: 7,
      name: 'الصالة الرياضية',
      type: 'sports',
      capacity: 200,
      location: 'المبنى د',
      status: 'available',
      lastMaintenance: '2024-09-15',
      nextMaintenance: '2024-12-15',
      equipment: ['أطواق كرة السلة', 'شبكة الكرة الطائرة', 'لوحة النتائج'],
      supervisor: 'المدرب أحمد'
    },
    {
      id: 8,
      name: 'ملعب كرة القدم',
      type: 'sports',
      capacity: 500,
      location: 'الساحة الخارجية',
      status: 'available',
      lastMaintenance: '2024-10-20',
      nextMaintenance: '2025-01-20',
      equipment: ['مرمى', 'مدرجات'],
      supervisor: 'المدرب علي'
    },
    {
      id: 9,
      name: 'القاعة الكبرى',
      type: 'hall',
      capacity: 400,
      location: 'المبنى هـ',
      status: 'available',
      lastMaintenance: '2024-10-05',
      nextMaintenance: '2024-12-05',
      equipment: ['مسرح', 'نظام صوتي', 'إضاءة', 'جهاز عرض'],
      supervisor: 'الإدارة'
    },
    {
      id: 10,
      name: 'المكتبة',
      type: 'hall',
      capacity: 100,
      location: 'المبنى و، الطابق الأول',
      status: 'available',
      lastMaintenance: '2024-10-12',
      nextMaintenance: '2024-12-12',
      equipment: ['رفوف كتب', 'طاولات دراسة', 'أجهزة حاسوب'],
      supervisor: 'الأستاذة ليلى'
    }
  ],

  bookings: [
    {
      id: 1,
      facilityId: 1,
      facilityName: 'مختبر الفيزياء',
      bookedBy: 'قسم العلوم',
      bookedById: 1,
      date: '2024-11-10',
      startTime: '09:00',
      endTime: '11:00',
      purpose: 'امتحان عملي في الفيزياء للصف العاشر',
      status: 'confirmed'
    },
    {
      id: 2,
      facilityId: 3,
      facilityName: 'مختبر الحاسوب 1',
      bookedBy: 'قسم تقنية المعلومات',
      bookedById: 2,
      date: '2024-11-10',
      startTime: '14:00',
      endTime: '16:00',
      purpose: 'تدريب على مهارات الحاسوب',
      status: 'confirmed'
    },
    {
      id: 3,
      facilityId: 7,
      facilityName: 'الصالة الرياضية',
      bookedBy: 'قسم التربية الرياضية',
      bookedById: 3,
      date: '2024-11-11',
      startTime: '10:00',
      endTime: '12:00',
      purpose: 'تدريب كرة السلة',
      status: 'pending'
    },
    {
      id: 4,
      facilityId: 9,
      facilityName: 'القاعة الكبرى',
      bookedBy: 'الإدارة المدرسية',
      bookedById: 4,
      date: '2024-11-15',
      startTime: '09:00',
      endTime: '12:00',
      purpose: 'اجتماع مجلس الآباء والمعلمين',
      status: 'confirmed'
    }
  ],

  getFacilities() {
    return this.facilities;
  },

  getFacilitiesByType(type) {
    return this.facilities.filter(f => f.type === type);
  },

  getFacilityById(id) {
    return this.facilities.find(f => f.id === id);
  },

  getBookings() {
    return this.bookings;
  },

  getBookingsByDate(date) {
    return this.bookings.filter(b => b.date === date);
  },

  createFacility(facilityData) {
    const newFacility = {
      id: this.facilities.length + 1,
      ...facilityData,
      status: 'available',
      lastMaintenance: new Date().toISOString().split('T')[0]
    };
    this.facilities.push(newFacility);
    return newFacility;
  },

  updateFacility(id, updates) {
    const facility = this.facilities.find(f => f.id === id);
    if (facility) {
      Object.assign(facility, updates);
      return facility;
    }
    return null;
  },

  deleteFacility(id) {
    const index = this.facilities.findIndex(f => f.id === id);
    if (index > -1) {
      this.facilities.splice(index, 1);
      return true;
    }
    return false;
  },

  createBooking(bookingData) {
    const newBooking = {
      id: this.bookings.length + 1,
      ...bookingData,
      status: 'pending'
    };
    this.bookings.push(newBooking);
    return newBooking;
  },

  updateBookingStatus(id, status) {
    const booking = this.bookings.find(b => b.id === id);
    if (booking) {
      booking.status = status;
      return booking;
    }
    return null;
  },

  deleteBooking(id) {
    const index = this.bookings.findIndex(b => b.id === id);
    if (index > -1) {
      this.bookings.splice(index, 1);
      return true;
    }
    return false;
  },

  getStats() {
    const today = new Date().toISOString().split('T')[0];
    const totalFacilities = this.facilities.length;
    const available = this.facilities.filter(f => f.status === 'available').length;
    const maintenance = this.facilities.filter(f => f.status === 'maintenance').length;
    const todayBookings = this.bookings.filter(b => b.date === today).length;

    return {
      total: totalFacilities,
      available: available,
      maintenance: maintenance,
      bookings: todayBookings
    };
  }
};
