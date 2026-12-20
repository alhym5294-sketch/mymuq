/* بيانات حضور الموظفين — بيانات تجريبية لمتابعة الحضور */

const HrAttendanceData = {
  dailyAttendance: [
    {
      id: 1,
      employeeId: 1,
      employeeName: 'سارة محمد',
      department: 'teaching',
      position: 'معلمة رياضيات',
      date: '2024-11-08',
      checkIn: '07:45',
      checkOut: '14:30',
      status: 'present',
      workingHours: 6.75
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      department: 'teaching',
      position: 'معلم فيزياء',
      date: '2024-11-08',
      checkIn: '08:15',
      checkOut: '14:30',
      status: 'late',
      workingHours: 6.25
    },
    {
      id: 3,
      employeeId: 3,
      employeeName: 'فاطمة الزهراء',
      department: 'teaching',
      position: 'معلمة أحياء',
      date: '2024-11-08',
      checkIn: null,
      checkOut: null,
      status: 'absent',
      workingHours: 0
    },
    {
      id: 4,
      employeeId: 4,
      employeeName: 'عمر خالد',
      department: 'admin',
      position: 'محاسب',
      date: '2024-11-08',
      checkIn: '07:30',
      checkOut: '15:00',
      status: 'present',
      workingHours: 7.5
    }
  ],

  monthlyAttendance: [
    {
      id: 1,
      employeeId: 1,
      employeeName: 'سارة محمد',
      department: 'teaching',
      month: 11,
      year: 2024,
      daysPresent: 20,
      daysAbsent: 1,
      daysLate: 1,
      totalDays: 22,
      attendanceRate: 95.5
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      department: 'teaching',
      month: 11,
      year: 2024,
      daysPresent: 19,
      daysAbsent: 2,
      daysLate: 2,
      totalDays: 22,
      attendanceRate: 86.4
    },
    {
      id: 3,
      employeeId: 3,
      employeeName: 'فاطمة الزهراء',
      department: 'teaching',
      month: 11,
      year: 2024,
      daysPresent: 18,
      daysAbsent: 3,
      daysLate: 1,
      totalDays: 22,
      attendanceRate: 81.8
    },
    {
      id: 4,
      employeeId: 4,
      employeeName: 'عمر خالد',
      department: 'admin',
      month: 11,
      year: 2024,
      daysPresent: 22,
      daysAbsent: 0,
      daysLate: 0,
      totalDays: 22,
      attendanceRate: 100
    }
  ],

  attendanceRecords: [
    {
      id: 1,
      date: '2024-11-08',
      totalEmployees: 4,
      present: 3,
      absent: 1,
      late: 1
    },
    {
      id: 2,
      date: '2024-11-07',
      totalEmployees: 4,
      present: 4,
      absent: 0,
      late: 0
    },
    {
      id: 3,
      date: '2024-11-06',
      totalEmployees: 4,
      present: 3,
      absent: 1,
      late: 2
    }
  ],

  leaveRequests: [
    {
      id: 1,
      employeeId: 3,
      employeeName: 'فاطمة الزهراء',
      type: 'sick',
      fromDate: '2024-11-08',
      toDate: '2024-11-09',
      days: 2,
      reason: 'مرض',
      status: 'approved',
      requestedDate: '2024-11-07'
    },
    {
      id: 2,
      employeeId: 2,
      employeeName: 'علي حسن',
      type: 'annual',
      fromDate: '2024-11-20',
      toDate: '2024-11-22',
      days: 3,
      reason: 'إجازة عائلية',
      status: 'pending',
      requestedDate: '2024-11-08'
    }
  ],

  getDailyAttendance() {
    return this.dailyAttendance;
  },

  getMonthlyAttendance() {
    return this.monthlyAttendance;
  },

  getAttendanceRecords() {
    return this.attendanceRecords;
  },

  getLeaveRequests() {
    return this.leaveRequests;
  },

  markAttendance(attendanceData) {
    const newAttendance = {
      id: this.dailyAttendance.length + 1,
      ...attendanceData,
      checkOut: null,
      workingHours: 0
    };
    this.dailyAttendance.push(newAttendance);
    return newAttendance;
  },

  updateCheckOut(id, checkOutTime) {
    const attendance = this.dailyAttendance.find(a => a.id === id);
    if (attendance) {
      attendance.checkOut = checkOutTime;
      const checkInParts = attendance.checkIn.split(':');
      const checkOutParts = checkOutTime.split(':');
      const hours = parseInt(checkOutParts[0]) - parseInt(checkInParts[0]);
      const minutes = parseInt(checkOutParts[1]) - parseInt(checkInParts[1]);
      attendance.workingHours = hours + (minutes / 60);
      return attendance;
    }
    return null;
  },

  approveLeave(id) {
    const leave = this.leaveRequests.find(l => l.id === id);
    if (leave) {
      leave.status = 'approved';
      return leave;
    }
    return null;
  },

  rejectLeave(id) {
    const leave = this.leaveRequests.find(l => l.id === id);
    if (leave) {
      leave.status = 'rejected';
      return leave;
    }
    return null;
  },

  getStats() {
    const today = new Date().toISOString().split('T')[0];
    const todayAttendance = this.dailyAttendance.filter(a => a.date === today);

    const present = todayAttendance.filter(a => a.status === 'present').length;
    const absent = todayAttendance.filter(a => a.status === 'absent').length;
    const late = todayAttendance.filter(a => a.status === 'late').length;
    const total = todayAttendance.length;
    const rate = total > 0 ? Math.round((present / total) * 100) : 0;

    return {
      present: present,
      absent: absent,
      late: late,
      rate: rate
    };
  }
};
