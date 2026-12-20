const FinanceData = {
  fees: [
    { id:'FEE-01', student:'ST-2024-0847', name:'فاطمة الزهراء', nameAr:'فاطمة الزهراء', amount:2500000, paid:2000000, status:'partial' },
    { id:'FEE-02', student:'ST-2024-0848', name:'عمر كاظم', nameAr:'عمر كاظم', amount:2800000, paid:2800000, status:'paid' },
    { id:'FEE-03', student:'ST-2024-0849', name:'مريم سعد', nameAr:'مريم سعد', amount:2200000, paid:0, status:'unpaid' },
    { id:'FEE-04', student:'ST-2024-0850', name:'أحمد يوسف', nameAr:'أحمد يوسف', amount:3000000, paid:1500000, status:'partial' },
    { id:'FEE-05', student:'ST-2024-0854', name:'مصطفى رعد', nameAr:'مصطفى رعد', amount:3200000, paid:1000000, status:'overdue' }
  ],
  installments: [
    { id:'INS-01', student:'ST-2024-0847', due:'2025-08-01', amount:500000, status:'pending' },
    { id:'INS-02', student:'ST-2024-0850', due:'2025-07-20', amount:750000, status:'pending' },
    { id:'INS-03', student:'ST-2024-0854', due:'2025-07-05', amount:800000, status:'overdue' },
    { id:'INS-04', student:'ST-2024-0848', due:'2025-06-01', amount:700000, status:'paid' }
  ],
  payments: [
    { id:'PAY-901', student:'ST-2024-0848', amount:250000, method:'نقدًا', date:'2025-07-13', ref:'RCPT-4412' },
    { id:'PAY-902', student:'ST-2024-0847', amount:450000, method:'تحويل بنكي', date:'2025-07-12', ref:'RCPT-4410' },
    { id:'PAY-903', student:'ST-2024-0850', amount:300000, method:'زين كاش', date:'2025-07-10', ref:'RCPT-4401' }
  ],
  expenses: [
    { id:'EXP-01', category:'رواتب', categoryAr:'رواتب', amount:18500000, date:'2025-07-01', note:'رواتب شهر تموز' },
    { id:'EXP-02', category:'خدمات', categoryAr:'خدمات', amount:1250000, date:'2025-07-05', note:'كهرباء وماء' },
    { id:'EXP-03', category:'مستلزمات', categoryAr:'مستلزمات', amount:780000, date:'2025-07-08', note:'مواد المختبر' },
    { id:'EXP-04', category:'صيانة', categoryAr:'صيانة', amount:2100000, date:'2025-07-09', note:'إصلاح المكيفات في المبنى ب' }
  ],
  fmt(n){ return 'د.ع ' + Number(n).toLocaleString('en-IQ'); }
};
