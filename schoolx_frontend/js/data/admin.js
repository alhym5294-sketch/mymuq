const AdminData = {
  users: [
    { id:'U-01', name:'أحمد حسن', nameAr:'أحمد حسن', email:'admin@school.iq', role:'مدير', status:'active' },
    { id:'U-02', name:'سارة محمد', nameAr:'سارة محمد', email:'sara.m@school.iq', role:'معلم', status:'active' },
    { id:'U-03', name:'بسام الراوي', nameAr:'بسام الراوي', email:'finance@school.iq', role:'محاسب', status:'active' },
    { id:'U-04', name:'نور قيس', nameAr:'نور قيس', email:'noor.q@school.iq', role:'مسجل', status:'active' },
    { id:'U-05', name:'ضيف تجريبي', nameAr:'ضيف تجريبي', email:'guest@school.iq', role:'زائر', status:'inactive' }
  ],
  roles: ['مدير','معلم','محاسب','مسجل','زائر'],
  modules: ['Students','Teachers','Academic','Finance','Library','Transport','Reports','AI','Settings'],
  // المدير يملك كل الصلاحيات — مصفوفة مبسطة
  permissions: {
    'مدير':[1,1,1,1,1,1,1,1,1],
    'معلم':[1,1,1,0,1,0,1,1,0],
    'محاسب':[1,0,0,1,0,0,1,0,0],
    'مسجل':[1,1,1,0,0,0,0,0,0],
    'زائر':[1,1,1,0,1,1,1,0,0]
  },
  logs: [
    { time:'2025-07-14 09:12', user:'أحمد حسن', action:'تحديث دفعة PAY-902', actionAr:'تحديث دفعة PAY-902' },
    { time:'2025-07-14 08:50', user:'سارة محمد', action:'نشر واجب HW-01', actionAr:'نشر واجب HW-01' },
    { time:'2025-07-13 16:20', user:'نور قيس', action:'إنشاء قبول ADM-107', actionAr:'إنشاء قبول ADM-107' },
    { time:'2025-07-13 14:05', user:'بسام الراوي', action:'تصدير تقرير مالي', actionAr:'تصدير تقرير مالي' },
    { time:'2025-07-13 11:40', user:'أحمد حسن', action:'تغيير صلاحية نور قيس', actionAr:'تغيير صلاحية نور قيس' }
  ]
};