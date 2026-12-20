/* بيانات إدارة الإجازات — للمعلمين والطلاب */

const LeavesData = {
  teacherLeaves: [
    {
      id: 1,
      teacherId: 1,
      teacherName: 'سارة محمد',
      type: 'annual',
      fromDate: '2024-11-10',
      toDate: '2024-11-15',
      days: 5,
      reason: 'عطلة عائلية',
      status: 'approved',
      requestedDate: '2024-11-01',
      approvedBy: 'أحمد حسن',
      approvedDate: '2024-11-02'
    },
    {
      id: 2,
      teacherId: 2,
      teacherName: 'علي حسن',
      type: 'sick',
      fromDate: '2024-11-08',
      toDate: '2024-11-09',
      days: 2,
      reason: 'موعد طبي',
      status: 'pending',
      requestedDate: '2024-11-07'
    },
    {
      id: 3,
      teacherId: 3,
      teacherName: 'فاطمة الزهراء',
      type: 'emergency',
      fromDate: '2024-11-05',
      toDate: '2024-11-05',
      days: 1,
      reason: 'حالة طارئة في العائلة',
      status: 'approved',
      requestedDate: '2024-11-05',
      approvedBy: 'أحمد حسن',
      approvedDate: '2024-11-05'
    },
    {
      id: 4,
      teacherId: 4,
      teacherName: 'عمر خالد',
      type: 'personal',
      fromDate: '2024-11-20',
      toDate: '2024-11-21',
      days: 2,
      reason: 'أمور شخصية',
      status: 'pending',
      requestedDate: '2024-11-06'
    },
    {
      id: 5,
      teacherId: 1,
      teacherName: 'سارة محمد',
      type: 'sick',
      fromDate: '2024-10-15',
      toDate: '2024-10-16',
      days: 2,
      reason: 'إنفلونزا',
      status: 'approved',
      requestedDate: '2024-10-14',
      approvedBy: 'أحمد حسن',
      approvedDate: '2024-10-14'
    }
  ],

  studentLeaves: [
    {
      id: 1,
      studentId: 1,
      studentName: 'أحمد علي',
      grade: '10',
      section: 'A',
      fromDate: '2024-11-12',
      toDate: '2024-11-14',
      days: 3,
      reason: 'رحلة عائلية',
      status: 'approved',
      requestedDate: '2024-11-08',
      approvedBy: 'أحمد حسن',
      approvedDate: '2024-11-08'
    },
    {
      id: 2,
      studentId: 2,
      studentName: 'ليلى حسن',
      grade: '9',
      section: 'B',
      fromDate: '2024-11-08',
      toDate: '2024-11-08',
      days: 1,
      reason: 'موعد طبي',
      status: 'pending',
      requestedDate: '2024-11-07'
    },
    {
      id: 3,
      studentId: 3,
      studentName: 'محمد عمر',
      grade: '11',
      section: 'A',
      fromDate: '2024-11-05',
      toDate: '2024-11-06',
      days: 2,
      reason: 'إجازة مرضية',
      status: 'approved',
      requestedDate: '2024-11-04',
      approvedBy: 'أحمد حسن',
      approvedDate: '2024-11-04'
    },
    {
      id: 4,
      studentId: 4,
      studentName: 'نور علي',
      grade: '8',
      section: 'C',
      fromDate: '2024-11-18',
      toDate: '2024-11-19',
      days: 2,
      reason: 'مناسبة عائلية',
      status: 'pending',
      requestedDate: '2024-11-06'
    }
  ],

  leaveBalance: [
    {
      teacherId: 1,
      teacherName: 'سارة محمد',
      annual: { total: 30, used: 7 },
      sick: { total: 15, used: 2 },
      personal: { total: 5, used: 0 }
    },
    {
      teacherId: 2,
      teacherName: 'علي حسن',
      annual: { total: 30, used: 5 },
      sick: { total: 15, used: 3 },
      personal: { total: 5, used: 1 }
    },
    {
      teacherId: 3,
      teacherName: 'فاطمة الزهراء',
      annual: { total: 30, used: 3 },
      sick: { total: 15, used: 1 },
      personal: { total: 5, used: 0 }
    },
    {
      teacherId: 4,
      teacherName: 'عمر خالد',
      annual: { total: 30, used: 10 },
      sick: { total: 15, used: 2 },
      personal: { total: 5, used: 2 }
    }
  ],

  getTeacherLeaves() {
    return this.teacherLeaves;
  },

  getStudentLeaves() {
    return this.studentLeaves;
  },

  getLeaveBalance() {
    return this.leaveBalance;
  },

  addTeacherLeave(leave) {
    const newLeave = {
      id: this.teacherLeaves.length + 1,
      ...leave,
      status: 'pending',
      requestedDate: new Date().toISOString().split('T')[0]
    };
    this.teacherLeaves.push(newLeave);
    return newLeave;
  },

  addStudentLeave(leave) {
    const newLeave = {
      id: this.studentLeaves.length + 1,
      ...leave,
      status: 'pending',
      requestedDate: new Date().toISOString().split('T')[0]
    };
    this.studentLeaves.push(newLeave);
    return newLeave;
  },

  updateLeaveStatus(id, status, approvedBy) {
    const teacherLeave = this.teacherLeaves.find(l => l.id === id);
    if (teacherLeave) {
      teacherLeave.status = status;
      teacherLeave.approvedBy = approvedBy;
      teacherLeave.approvedDate = new Date().toISOString().split('T')[0];
      return teacherLeave;
    }

    const studentLeave = this.studentLeaves.find(l => l.id === id);
    if (studentLeave) {
      studentLeave.status = status;
      studentLeave.approvedBy = approvedBy;
      studentLeave.approvedDate = new Date().toISOString().split('T')[0];
      return studentLeave;
    }
    return null;
  },

  getStats() {
    const today = new Date().toISOString().split('T')[0];
    const allLeaves = [...this.teacherLeaves, ...this.studentLeaves];

    return {
      pending: allLeaves.filter(l => l.status === 'pending').length,
      approved: allLeaves.filter(l => l.status === 'approved').length,
      rejected: allLeaves.filter(l => l.status === 'rejected').length,
      onLeave: allLeaves.filter(l => l.status === 'approved' && l.fromDate <= today && l.toDate >= today).length
    };
  }
};
