/* إعدادات التطبيق */
const Config = {
  APP_NAME: 'نظام إدارة المدارس',
  APP_VERSION: '1.0.0',
  STORAGE_PREFIX: 'school_erp_',

  ROUTES: {
    login: 'login.html',
    forgotPassword: 'forgot-password.html',
    resetPassword: 'reset-password.html',
    dashboard: 'dashboard.html'
  },

  DEFAULT_LOCALE: 'ar',
  SUPPORTED_LOCALES: ['ar'],

  DEFAULT_THEME: 'light',
  THEMES: ['light', 'dark'],

  BREAKPOINTS: {
    sm: 640,
    md: 768,
    lg: 1024,
    xl: 1280
  },

  TOAST_DURATION: 4000,

  /* رمز الصلاحية لكل شاشة — للعرض فقط؛ الخادم هو من يرفض فعلياً */
  NAV_PERMISSIONS: {
    students: 'students.view',
    admissions: 'admissions.view',
    teachers: 'hr.view',
    classes: 'academic.view',
    subjects: 'academic.view',
    timetables: 'academic.view',
    homework: 'academic.view',
    attendance: 'attendance.view',
    exams: 'grades.view',
    'online-exams': 'grades.view',
    grades: 'grades.view',
    results: 'grades.view',
    'exam-results': 'grades.view',
    certificates: 'grades.view',
    behavior: 'behavior.view',
    health: 'health.view',
    medical: 'health.view',
    finance: 'finance.view',
    announcements: 'comms.view',
    messages: 'comms.view',
    'messages-internal': 'comms.view',
    'parent-communication': 'comms.view',
    library: 'library.view',
    transport: 'transport.view',
    cafeteria: 'cafeteria.view',
    inventory: 'inventory.view',
    reports: 'reports.view',
    'hr-payroll': 'hr.view',
    'hr-attendance': 'hr.view',
    'hr-performance': 'hr.view',
    leaves: 'hr.view',
    facilities: 'facilities.view',
    users: 'users.view',
    roles: 'roles.view',
    settings: 'settings.view'
  },

  pagePermission(navId) {
    return Config.NAV_PERMISSIONS[navId] || null;
  },

  SIDEBAR_NAV: [
    {
      section: 'nav.main',
      items: [
        { id: 'dashboard', label: 'nav.dashboard', icon: 'layout-dashboard', href: 'dashboard.html' }
      ]
    },
    {
      section: 'nav.management',
      items: [
        { id: 'students', label: 'nav.students', icon: 'users', href: 'students.html' },
        { id: 'admissions', label: 'nav.admissions', icon: 'user-plus', href: 'admissions.html' },
        { id: 'teachers', label: 'nav.teachers', icon: 'graduation-cap', href: 'teachers.html' },
        { id: 'classes', label: 'nav.classes', icon: 'book-open', href: 'classes.html' },
        { id: 'subjects', label: 'nav.subjects', icon: 'book', href: 'subjects.html' }
      ]
    },
    {
      section: 'nav.academic',
      items: [
        { id: 'timetables', label: 'nav.timetables', icon: 'calendar', href: 'timetables.html' },
        { id: 'attendance', label: 'nav.attendance', icon: 'check-square', href: 'attendance.html' },
        { id: 'homework', label: 'nav.homework', icon: 'file-text', href: 'homework.html' },
        { id: 'exams', label: 'nav.exams', icon: 'clipboard-check', href: 'exams.html' },
        { id: 'online-exams', label: 'nav.onlineExams', icon: 'monitor', href: 'online-exams.html' },
        { id: 'grades', label: 'nav.grades', icon: 'bar-chart', href: 'grades.html' },
        { id: 'results', label: 'nav.results', icon: 'file-check', href: 'results.html' },
        { id: 'certificates', label: 'nav.certificates', icon: 'award', href: 'certificates.html' }
      ]
    },
    {
      section: 'nav.students',
      items: [
        { id: 'behavior', label: 'nav.behavior', icon: 'heart', href: 'behavior.html' },
        { id: 'health', label: 'nav.health', icon: 'activity', href: 'health.html' },
        { id: 'activities', label: 'nav.activities', icon: 'trophy', href: 'activities.html' },
        { id: 'medical', label: 'nav.medical', icon: 'stethoscope', href: 'medical.html' }
      ]
    },
    {
      section: 'nav.operations',
      items: [
        { id: 'finance', label: 'nav.finance', icon: 'wallet', href: 'finance.html' },
        { id: 'announcements', label: 'nav.announcements', icon: 'megaphone', href: 'announcements.html' },
        { id: 'messages', label: 'nav.messages', icon: 'mail', href: 'messages.html' },
        { id: 'messages-internal', label: 'nav.messagesInternal', icon: 'message-square', href: 'messages-internal.html' },
        { id: 'notifications', label: 'notifications.title', icon: 'bell', href: 'notifications.html' },
        { id: 'parent-communication', label: 'nav.parentCommunication', icon: 'users', href: 'parent-communication.html' },
        { id: 'library', label: 'nav.library', icon: 'library', href: 'library.html' },
        { id: 'transport', label: 'nav.transport', icon: 'bus', href: 'transport.html' },
        { id: 'cafeteria', label: 'nav.cafeteria', icon: 'coffee', href: 'cafeteria.html' },
        { id: 'archive', label: 'nav.archive', icon: 'archive', href: 'archive.html' },
        { id: 'inventory', label: 'nav.inventory', icon: 'package', href: 'inventory.html' },
        { id: 'reports', label: 'nav.reports', icon: 'pie-chart', href: 'reports.html' }
      ]
    },
    {
      section: 'nav.hr',
      items: [
        { id: 'hr-payroll', label: 'nav.hrPayroll', icon: 'wallet', href: 'hr-payroll.html' },
        { id: 'hr-attendance', label: 'nav.hrAttendance', icon: 'check-square', href: 'hr-attendance.html' },
        { id: 'hr-performance', label: 'nav.hrPerformance', icon: 'star', href: 'hr-performance.html' },
        { id: 'leaves', label: 'nav.leaves', icon: 'calendar-check', href: 'leaves.html' }
      ]
    },
    {
      section: 'nav.school',
      items: [
        { id: 'events', label: 'nav.events', icon: 'calendar', href: 'events.html' },
        { id: 'facilities', label: 'nav.facilities', icon: 'building', href: 'facilities.html' },
        { id: 'surveys', label: 'nav.surveys', icon: 'clipboard', href: 'surveys.html' },
        { id: 'meetings', label: 'nav.meetings', icon: 'users', href: 'meetings.html' }
      ]
    },
    {
      section: 'nav.ai',
      items: [
        { id: 'ai-center', label: 'nav.aiCenter', icon: 'sparkles', href: 'ai-center.html' }
      ]
    },
    {
      section: 'nav.system',
      items: [
        { id: 'users', label: 'nav.users', icon: 'user', href: 'users.html' },
        { id: 'roles', label: 'nav.roles', icon: 'shield', href: 'roles.html' },
        { id: 'activity-logs', label: 'nav.activityLogs', icon: 'activity', href: 'activity-logs.html' },
        { id: 'settings', label: 'nav.settings', icon: 'settings', href: 'settings.html' },
        { id: 'backup', label: 'nav.backup', icon: 'database', href: 'backup.html' }
      ]
    }
  ]
};
