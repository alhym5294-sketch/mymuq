const AcademicData = {
  years: [
    { id:'AY-2425', name:'2024 / 2025', status:'active', start:'2024-09-01', end:'2025-06-15' },
    { id:'AY-2324', name:'2023 / 2024', status:'closed', start:'2023-09-01', end:'2024-06-15' }
  ],
  stages: [
    { id:'STG-1', name:'الابتدائية', nameAr:'الابتدائية', grades:'1–6' },
    { id:'STG-2', name:'المتوسطة', nameAr:'المتوسطة', grades:'7–9' },
    { id:'STG-3', name:'الإعدادية', nameAr:'الإعدادية', grades:'10–12' }
  ],
  classes: [
    { id:'C-7A', grade:'7', section:'A', students:32, teacher:'سارة محمد', room:'قاعة 12' },
    { id:'C-7B', grade:'7', section:'B', students:30, teacher:'أحمد خالد', room:'قاعة 14' },
    { id:'C-9B', grade:'9', section:'B', students:28, teacher:'ليلى حسن', room:'قاعة 21' },
    { id:'C-10C', grade:'10', section:'C', students:26, teacher:'عمر فيصل', room:'قاعة 30' },
    { id:'C-12A', grade:'12', section:'A', students:24, teacher:'هدى كريم', room:'قاعة 40' }
  ],
  sections: [
    { id:'SEC-A', name:'A', capacity:35 },
    { id:'SEC-B', name:'B', capacity:35 },
    { id:'SEC-C', name:'C', capacity:30 }
  ],
  subjects: [
    { code:'MATH', name:'الرياضيات', nameAr:'الرياضيات', stage:'All', hours:5 },
    { code:'ARB', name:'اللغة العربية', nameAr:'اللغة العربية', stage:'All', hours:5 },
    { code:'ENG', name:'الإنجليزية', nameAr:'الإنجليزية', stage:'All', hours:4 },
    { code:'SCI', name:'العلوم', nameAr:'العلوم', stage:'Primary', hours:4 },
    { code:'PHY', name:'الفيزياء', nameAr:'الفيزياء', stage:'Secondary', hours:4 },
    { code:'CHEM', name:'الكيمياء', nameAr:'الكيمياء', stage:'Secondary', hours:3 },
    { code:'ISL', name:'التربية الإسلامية', nameAr:'التربية الإسلامية', stage:'All', hours:2 },
    { code:'SOC', name:'الاجتماعيات', nameAr:'الاجتماعيات', stage:'All', hours:3 }
  ],
  timetable: [
    { day:'الأحد', dayAr:'الأحد', periods:['الرياضيات 7-A','العربية 7-A','استراحة','العلوم 7-A','الإنجليزية 7-A','التربية الإسلامية 7-A'] },
    { day:'الاثنين', dayAr:'الاثنين', periods:['العربية 9-B','الرياضيات 9-B','استراحة','الإنجليزية 9-B','العلوم 9-B','التربية الرياضية 9-B'] },
    { day:'الثلاثاء', dayAr:'الثلاثاء', periods:['الفيزياء 12-A','الكيمياء 12-A','استراحة','العربية 12-A','الرياضيات 12-A','الإنجليزية 12-A'] },
    { day:'الأربعاء', dayAr:'الأربعاء', periods:['العلوم 7-B','الرياضيات 7-B','استراحة','العربية 7-B','الاجتماعيات 7-B','التربية الفنية 7-B'] },
    { day:'الخميس', dayAr:'الخميس', periods:['الإنجليزية 10-C','الرياضيات 10-C','استراحة','الفيزياء 10-C','الكيمياء 10-C','العربية 10-C'] }
  ],
  homework: [
    { id:'HW-01', title:'ورقة عمل الجبر 4', titleAr:'ورقة عمل الجبر 4', class:'7-A', subject:'الرياضيات', due:'2025-07-16', status:'pending' },
    { id:'HW-02', title:'فهم المقروء', titleAr:'فهم المقروء', class:'9-B', subject:'العربية', due:'2025-07-15', status:'pending' },
    { id:'HW-03', title:'تقرير مختبر — الأحماض', titleAr:'تقرير مختبر — الأحماض', class:'12-A', subject:'الكيمياء', due:'2025-07-12', status:'submitted' },
    { id:'HW-04', title:'موضوع: مدينتي', titleAr:'موضوع: مدينتي', class:'10-C', subject:'الإنجليزية', due:'2025-07-18', status:'overdue' }
  ],
  exams: [
    { id:'EX-01', name:'منتصف الفصل — رياضيات', nameAr:'منتصف الفصل — رياضيات', class:'7-A', date:'2025-07-20', status:'scheduled' },
    { id:'EX-02', name:'اختبار قواعد العربية', nameAr:'اختبار قواعد العربية', class:'9-B', date:'2025-07-18', status:'scheduled' },
    { id:'EX-03', name:'امتحان تجريبي فيزياء', nameAr:'امتحان تجريبي فيزياء', class:'12-A', date:'2025-07-25', status:'scheduled' },
    { id:'EX-04', name:'اختبار قصير علوم 3', nameAr:'اختبار قصير علوم 3', class:'7-B', date:'2025-07-14', status:'completed' }
  ],
  grades: [
    { student:'فاطمة الزهراء', studentAr:'فاطمة الزهراء', class:'7-A', subject:'الرياضيات', score:88, term:'T2' },
    { student:'عمر كاظم', studentAr:'عمر كاظم', class:'9-B', subject:'العربية', score:91, term:'T2' },
    { student:'مريم سعد', studentAr:'مريم سعد', class:'5-A', subject:'العلوم', score:85, term:'T2' },
    { student:'أحمد يوسف', studentAr:'أحمد يوسف', class:'10-C', subject:'الإنجليزية', score:79, term:'T2' },
    { student:'ياسر طه', studentAr:'ياسر طه', class:'12-A', subject:'الفيزياء', score:93, term:'T2' }
  ],
  certificates: [
    { id:'CERT-01', student:'ياسر طه عبيد', studentAr:'ياسر طه عبيد', type:'Graduation', typeAr:'تخرج', year:'2025', status:'issued' },
    { id:'CERT-02', student:'مصطفى رعد', studentAr:'مصطفى رعد', type:'Honor Roll', typeAr:'لوحة الشرف', year:'2025', status:'issued' },
    { id:'CERT-03', student:'فاطمة الزهراء', studentAr:'فاطمة الزهراء', type:'Attendance', typeAr:'حضور متميز', year:'2025', status:'pending' }
  ]
};
