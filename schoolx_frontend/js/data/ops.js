const OpsData = {
  announcements: [
    { id:'AN-1', title:'اجتماع أولياء الأمور', titleAr:'اجتماع أولياء الأمور', date:'2025-07-14', audience:'Parents', status:'active', message:'يرجى حضور اجتماع أولياء الأمور والمعلمين الربعي لمناقشة تقدم الطلاب.', messageAr:'يرجى حضور اجتماع أولياء الأمور والمعلمين الربعي لمناقشة تقدم الطلاب.' },
    { id:'AN-2', title:'جدول امتحانات منتصف الفصل', titleAr:'جدول امتحانات منتصف الفصل', date:'2025-07-12', audience:'All', status:'active', message:'تم نشر جدول امتحانات منتصف الفصل. يرجى من الطلاب مراجعة التواريخ.', messageAr:'تم نشر جدول امتحانات منتصف الفصل. يرجى من الطلاب مراجعة التواريخ.' },
    { id:'AN-3', title:'التسجيل لليوم الرياضي', titleAr:'التسجيل لليوم الرياضي', date:'2025-07-10', audience:'Students', status:'scheduled', message:'التسجيل لليوم الرياضي السنوي متاح الآن. يرجى التسجيل قبل 15 تموز.', messageAr:'التسجيل لليوم الرياضي السنوي متاح الآن. يرجى التسجيل قبل 15 تموز.' }
  ],
  messages: [
    { id:'MSG-1', from:'سارة محمد', fromAr:'سارة محمد', subject:'واجب الصف 7-أ', subjectAr:'واجب الصف 7-أ', preview:'يرجى تذكير أولياء الأمور…', time:'10:20', unread:true },
    { id:'MSG-2', from:'القسم المالي', fromAr:'القسم المالي', subject:'تذكير بالرسوم', subjectAr:'تذكير بالرسوم', preview:'جاهز لإرسال 48 تذكيراً', time:'أمس', unread:true },
    { id:'MSG-3', from:'المدير', fromAr:'المدير', subject:'إحاطة أسبوعية', subjectAr:'إحاطة أسبوعية', preview:'جدول الأعمال مرفق', time:'الاثنين', unread:false }
  ],
  notifications: [
    { id:'N1', title:'طلب قبول جديد', titleAr:'طلب قبول جديد', text:'وصل طلب للصف الخامس', textAr:'وصل طلب للصف الخامس', time:'5 دقائق', unread:true },
    { id:'N2', title:'دفعة مستلمة', titleAr:'دفعة مستلمة', text:'450,000 د.ع — ST-2024-0847', textAr:'450,000 د.ع — ST-2024-0847', time:'ساعة', unread:true },
    { id:'N3', title:'انخفاض الحضور', titleAr:'انخفاض الحضور', text:'الصف 3-ب أقل من 85%', textAr:'الصف 3-ب أقل من 85%', time:'3 ساعات', unread:false }
  ],
  books: [
    { id:'BK-01', title:'قواعد اللغة العربية للصف السابع', titleAr:'قواعد اللغة العربية للصف السابع', author:'م. الرشيد', copies:12, available:7, status:'available' },
    { id:'BK-02', title:'الفيزياء الحديثة', titleAr:'الفيزياء الحديثة', author:'س. نوري', copies:8, available:0, status:'borrowed' },
    { id:'BK-03', title:'تاريخ العراق', titleAr:'تاريخ العراق', author:'ك. عباس', copies:15, available:11, status:'available' },
    { id:'BK-04', title:'قصص إنجليزية للمستوى A2', titleAr:'قصص إنجليزية للمستوى A2', author:'دار كامبريدج', copies:20, available:14, status:'available' },
    { id:'BK-05', title:'دليل مختبر الكيمياء', titleAr:'دليل مختبر الكيمياء', author:'هـ. كريم', copies:10, available:0, status:'overdue' }
  ],
  routes: [
    { id:'RT-01', name:'دائرة الكرادة', nameAr:'دائرة الكرادة', bus:'الحافلة 12', driver:'علي حسين', students:28, status:'active' },
    { id:'RT-02', name:'خط المنصور', nameAr:'خط المنصور', bus:'الحافلة 05', driver:'حسن كاظم', students:22, status:'active' },
    { id:'RT-03', name:'مدينة الصدر صباحاً', nameAr:'مدينة الصدر صباحاً', bus:'الحافلة 09', driver:'عمر سعيد', students:30, status:'active' }
  ]
};