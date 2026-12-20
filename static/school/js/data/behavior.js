/* بيانات السلوك والمكافآت */
const BehaviorData = {
  incidents: [],
  points: [],
  certificates: [],
  notifications: [],

  init() {
    this.incidents = Store.behaviorIncidents.sync() || this._seedIncidents();
    this.points = Store.behaviorPoints.sync() || this._seedPoints();
    this.certificates = Store.behaviorCertificates.sync() || this._seedCertificates();
    this.notifications = Store.behaviorNotifications.sync() || this._seedNotifications();
  },

  _seedIncidents() {
    return [
      {
        id: 'INC-001',
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        type: 'positive',
        incident: 'incidentHelp',
        points: 5,
        date: '2025-01-15',
        reportedBy: 'سارة محمد',
        status: 'resolved',
        description: 'ساعدت زميلاً لها في إنجاز الواجب',
        actionTaken: 'verbalWarning'
      },
      {
        id: 'INC-002',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        type: 'negative',
        incident: 'incidentLate',
        points: -2,
        date: '2025-01-14',
        reportedBy: 'علي حسين',
        status: 'pending',
        description: 'التأخر عن الحصة الدراسية',
        actionTaken: 'warning'
      },
      {
        id: 'INC-003',
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        type: 'positive',
        incident: 'incidentLeadership',
        points: 10,
        date: '2025-01-13',
        reportedBy: 'سارة محمد',
        status: 'resolved',
        description: 'قاد مشروعاً جماعياً بنجاح',
        actionTaken: 'none'
      },
      {
        id: 'INC-004',
        studentId: 'ST-2024-0855',
        studentName: 'ياسر طه عبيد',
        studentNameAr: 'ياسر طه عبيد',
        grade: '12',
        section: 'A',
        type: 'negative',
        incident: 'incidentHomework',
        points: -3,
        date: '2025-01-12',
        reportedBy: 'نور قيس',
        status: 'resolved',
        description: 'تسليم واجب غير مكتمل',
        actionTaken: 'writtenWarning'
      }
    ];
  },

  _seedPoints() {
    return [
      {
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        positivePoints: 45,
        negativePoints: -5,
        totalPoints: 40,
        level: 'levelGold',
        badges: ['badgeHelper', 'badgeAchiever'],
        behaviorTrend: 'improving'
      },
      {
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        grade: '9',
        section: 'B',
        positivePoints: 30,
        negativePoints: -15,
        totalPoints: 15,
        level: 'levelSilver',
        badges: ['badgeAchiever'],
        behaviorTrend: 'stable'
      },
      {
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        positivePoints: 65,
        negativePoints: -8,
        totalPoints: 57,
        level: 'levelPlatinum',
        badges: ['badgeLeader', 'badgeAchiever', 'badgeCreative'],
        behaviorTrend: 'improving'
      },
      {
        studentId: 'ST-2024-0855',
        studentName: 'ياسر طه عبيد',
        studentNameAr: 'ياسر طه عبيد',
        grade: '12',
        section: 'A',
        positivePoints: 25,
        negativePoints: -20,
        totalPoints: 5,
        level: 'levelBronze',
        badges: [],
        behaviorTrend: 'declining'
      }
    ];
  },

  _seedCertificates() {
    return [
      {
        id: 'CERT-001',
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        grade: '10',
        section: 'C',
        type: 'excellent',
        issueDate: '2025-01-10',
        issuedBy: 'مدير المدرسة',
        status: 'issued'
      },
      {
        id: 'CERT-002',
        studentId: 'ST-2024-0847',
        studentName: 'فاطمة الزهراء حسن',
        studentNameAr: 'فاطمة الزهراء حسن',
        grade: '7',
        section: 'A',
        type: 'helpful',
        issueDate: '2025-01-08',
        issuedBy: 'سارة محمد',
        status: 'issued'
      }
    ];
  },

  _seedNotifications() {
    return [
      {
        id: 'NOTIF-001',
        studentId: 'ST-2024-0848',
        studentName: 'عمر كاظم محمود',
        studentNameAr: 'عمر كاظم محمود',
        parentName: 'كاظم محمود صالح',
        type: 'negative',
        message: 'تأخر ابنكم عن الحصة الدراسية في 2025-01-14',
        sentDate: '2025-01-14',
        method: 'sms',
        status: 'sent'
      },
      {
        id: 'NOTIF-002',
        studentId: 'ST-2024-0850',
        studentName: 'أحمد يوسف إبراهيم',
        studentNameAr: 'أحمد يوسف إبراهيم',
        parentName: 'يوسف إبراهيم جليل',
        type: 'positive',
        message: 'أظهر ابنكم قيادة متميزة في المشروع الجماعي',
        sentDate: '2025-01-13',
        method: 'email',
        status: 'sent'
      }
    ];
  },

  addIncident(incident) {
    incident.id = `INC-${Date.now()}`;
    this.incidents.push(incident);
    Store.behaviorIncidents.save(this.incidents);
    this.updateStudentPoints(incident.studentId, incident.points);
    return incident;
  },

  updateStudentPoints(studentId, points) {
    const studentPoints = this.points.find(p => p.studentId === studentId);
    if (studentPoints) {
      if (points > 0) {
        studentPoints.positivePoints += points;
      } else {
        studentPoints.negativePoints += points;
      }
      studentPoints.totalPoints = studentPoints.positivePoints + studentPoints.negativePoints;
      studentPoints.level = this.calculateLevel(studentPoints.totalPoints);
      Store.behaviorPoints.save(this.points);
    }
  },

  calculateLevel(totalPoints) {
    if (totalPoints >= 50) return 'levelPlatinum';
    if (totalPoints >= 30) return 'levelGold';
    if (totalPoints >= 15) return 'levelSilver';
    if (totalPoints >= 5) return 'levelBronze';
    return 'levelBeginner';
  },

  addCertificate(certificate) {
    certificate.id = `CERT-${Date.now()}`;
    certificate.status = 'issued';
    this.certificates.push(certificate);
    Store.behaviorCertificates.save(this.certificates);
    return certificate;
  },

  sendNotification(notification) {
    notification.id = `NOTIF-${Date.now()}`;
    notification.status = 'sent';
    notification.sentDate = new Date().toISOString().split('T')[0];
    this.notifications.push(notification);
    Store.behaviorNotifications.save(this.notifications);
    return notification;
  },

  getIncidentsByStudent(studentId) {
    return this.incidents.filter(i => i.studentId === studentId);
  },

  getPointsByStudent(studentId) {
    return this.points.find(p => p.studentId === studentId);
  },

  getCertificatesByStudent(studentId) {
    return this.certificates.filter(c => c.studentId === studentId);
  },

  getNotificationsByStudent(studentId) {
    return this.notifications.filter(n => n.studentId === studentId);
  },

  getStats() {
    return {
      totalStudents: this.points.length,
      positivePoints: this.points.reduce((sum, p) => sum + p.positivePoints, 0),
      negativePoints: this.points.reduce((sum, p) => sum + Math.abs(p.negativePoints), 0),
      topStudents: this.points.filter(p => p.level === 'levelPlatinum' || p.level === 'levelGold').length
    };
  }
};
