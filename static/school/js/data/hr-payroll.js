/* بيانات رواتب الموظفين — بيانات تجريبية لإدارة الرواتب */

const HrPayrollData = {
  salaries: [
    {
      id: 1,
      employeeId: 1,
      employeeName: 'سارة محمد',
      department: 'teaching',
      position: 'معلمة رياضيات',
      basicSalary: 1500000,
      housingAllowance: 300000,
      transportAllowance: 150000,
      medicalAllowance: 100000,
      totalAllowances: 550000,
      socialInsurance: 75000,
      tax: 150000,
      otherDeductions: 0,
      totalDeductions: 225000,
      netSalary: 1825000,
      month: 11,
      year: 2024,
      status: 'paid',
      paymentDate: '2024-11-01'
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      department: 'teaching',
      position: 'معلم فيزياء',
      basicSalary: 1600000,
      housingAllowance: 300000,
      transportAllowance: 150000,
      medicalAllowance: 100000,
      totalAllowances: 550000,
      socialInsurance: 80000,
      tax: 160000,
      otherDeductions: 50000,
      totalDeductions: 290000,
      netSalary: 1860000,
      month: 11,
      year: 2024,
      status: 'paid',
      paymentDate: '2024-11-01'
    },
    {
      id: 3,
      employeeId: 3,
      employeeName: 'فاطمة الزهراء',
      department: 'teaching',
      position: 'معلمة أحياء',
      basicSalary: 1550000,
      housingAllowance: 300000,
      transportAllowance: 150000,
      medicalAllowance: 100000,
      totalAllowances: 550000,
      socialInsurance: 77500,
      tax: 155000,
      otherDeductions: 0,
      totalDeductions: 232500,
      netSalary: 1867500,
      month: 11,
      year: 2024,
      status: 'pending',
      paymentDate: null
    },
    {
      id: 4,
      employeeId: 4,
      employeeName: 'عمر خالد',
      department: 'admin',
      position: 'محاسب',
      basicSalary: 1200000,
      housingAllowance: 250000,
      transportAllowance: 100000,
      medicalAllowance: 80000,
      totalAllowances: 430000,
      socialInsurance: 60000,
      tax: 120000,
      otherDeductions: 0,
      totalDeductions: 180000,
      netSalary: 1450000,
      month: 11,
      year: 2024,
      status: 'pending',
      paymentDate: null
    }
  ],

  monthlySalary: [
    {
      id: 1,
      employeeId: 1,
      employeeName: 'سارة محمد',
      daysWorked: 22,
      totalDays: 22,
      basicSalary: 1500000,
      overtime: 0,
      overtimePay: 0,
      bonus: 0,
      totalDeductions: 225000,
      netSalary: 1825000
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      daysWorked: 22,
      totalDays: 22,
      basicSalary: 1600000,
      overtime: 10,
      overtimePay: 100000,
      bonus: 50000,
      totalDeductions: 290000,
      netSalary: 2010000
    }
  ],

  paymentHistory: [
    {
      id: 1,
      period: 'أكتوبر 2024',
      totalPaid: 7200000,
      employeesCount: 4,
      processedDate: '2024-10-01'
    },
    {
      id: 2,
      period: 'سبتمبر 2024',
      totalPaid: 7150000,
      employeesCount: 4,
      processedDate: '2024-09-01'
    },
    {
      id: 3,
      period: 'أغسطس 2024',
      totalPaid: 7100000,
      employeesCount: 4,
      processedDate: '2024-08-01'
    }
  ],

  deductions: [
    {
      id: 1,
      name: 'التأمينات الاجتماعية',
      type: 'percentage',
      percentage: 5,
      description: 'خصم إلزامي من الراتب'
    },
    {
      id: 2,
      name: 'ضريبة الدخل',
      type: 'percentage',
      percentage: 10,
      description: 'ضريبة الدخل الشهري'
    },
    {
      id: 3,
      name: 'سلفة',
      type: 'fixed',
      percentage: 0,
      description: 'سلفة قسطية'
    },
    {
      id: 4,
      name: 'الغياب بدون إذن',
      type: 'fixed',
      percentage: 0,
      description: 'خصم يوم الغياب'
    }
  ],

  getSalaries() {
    return this.salaries;
  },

  getMonthlySalary() {
    return this.monthlySalary;
  },

  getPaymentHistory() {
    return this.paymentHistory;
  },

  getDeductions() {
    return this.deductions;
  },

  addSalary(salaryData) {
    const newSalary = {
      id: this.salaries.length + 1,
      ...salaryData,
      status: 'pending',
      paymentDate: null
    };
    this.salaries.push(newSalary);
    return newSalary;
  },

  updateSalaryStatus(id, status) {
    const salary = this.salaries.find(s => s.id === id);
    if (salary) {
      salary.status = status;
      salary.paymentDate = status === 'paid' ? new Date().toISOString().split('T')[0] : null;
      return salary;
    }
    return null;
  },

  addDeduction(deductionData) {
    const newDeduction = {
      id: this.deductions.length + 1,
      ...deductionData
    };
    this.deductions.push(newDeduction);
    return newDeduction;
  },

  deleteDeduction(id) {
    const index = this.deductions.findIndex(d => d.id === id);
    if (index > -1) {
      this.deductions.splice(index, 1);
      return true;
    }
    return false;
  },

  getStats() {
    const totalSalary = this.salaries.reduce((sum, s) => sum + s.netSalary, 0);
    const paid = this.salaries.filter(s => s.status === 'paid').reduce((sum, s) => sum + s.netSalary, 0);
    const pending = this.salaries.filter(s => s.status === 'pending').reduce((sum, s) => sum + s.netSalary, 0);
    const deductions = this.salaries.reduce((sum, s) => sum + s.totalDeductions, 0);

    return {
      total: totalSalary,
      paid: paid,
      pending: pending,
      deductions: deductions
    };
  }
};
