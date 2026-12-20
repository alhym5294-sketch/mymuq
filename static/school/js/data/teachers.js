const TeachersData = {
  list: [
    { id:'T-101', name:'سارة محمد علي', nameAr:'سارة محمد علي', subject:'الرياضيات', subjectAr:'الرياضيات', phone:'0770 111 2233', email:'sara.m@school.iq', status:'active', years:8, attendance:96, performance:4.7 },
    { id:'T-102', name:'أحمد خالد نوري', nameAr:'أحمد خالد نوري', subject:'العربية', subjectAr:'العربية', phone:'0780 222 3344', email:'ahmed.k@school.iq', status:'active', years:12, attendance:98, performance:4.9 },
    { id:'T-103', name:'ليلى حسن جاسم', nameAr:'ليلى حسن جاسم', subject:'العلوم', subjectAr:'العلوم', phone:'0750 333 4455', email:'layla.h@school.iq', status:'active', years:6, attendance:94, performance:4.5 },
    { id:'T-104', name:'عمر فيصل رضا', nameAr:'عمر فيصل رضا', subject:'الإنجليزية', subjectAr:'الإنجليزية', phone:'0771 444 5566', email:'omar.f@school.iq', status:'active', years:5, attendance:92, performance:4.3 },
    { id:'T-105', name:'نور بسام كاظم', nameAr:'نور بسام كاظم', subject:'التربية الإسلامية', subjectAr:'التربية الإسلامية', phone:'0781 555 6677', email:'noor.b@school.iq', status:'active', years:10, attendance:99, performance:4.8 },
    { id:'T-106', name:'مصطفى عادل سعيد', nameAr:'مصطفى عادل سعيد', subject:'الاجتماعيات', subjectAr:'الاجتماعيات', phone:'0751 666 7788', email:'mustafa.a@school.iq', status:'inactive', years:4, attendance:88, performance:4.0 },
    { id:'T-107', name:'هدى كريم فليح', nameAr:'هدى كريم فليح', subject:'الفيزياء', subjectAr:'الفيزياء', phone:'0772 777 8899', email:'huda.k@school.iq', status:'active', years:7, attendance:95, performance:4.6 },
    { id:'T-108', name:'ياسر مهدي عبيد', nameAr:'ياسر مهدي عبيد', subject:'الكيمياء', subjectAr:'الكيمياء', phone:'0782 888 9900', email:'yasir.m@school.iq', status:'active', years:9, attendance:97, performance:4.7 }
  ],
  display(t){ return I18n.isRTL() ? t.nameAr : t.name; },
  subject(t){ return I18n.isRTL() ? t.subjectAr : t.subject; },
  getById(id){ return this.list.find(t => t.id === id) || this.list[0]; }
};
