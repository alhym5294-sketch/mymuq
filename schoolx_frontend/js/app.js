/* تهيئة التطبيق */
const App = {
  async init(options = {}) {
    const { page = null, requireAuth = false, shell = false, breadcrumbs = [], activeNav = null } = options;

    Theme.init();
    await I18n.init();
    Toast.init();
    Dropdown.init();

    if (Api.ONLINE) await Session.load();

    if (requireAuth) {
      if (!Router.requireAuth()) return;
      const required = Api.ONLINE ? Config.pagePermission(activeNav || page) : null;
      const denied = !!required && !Session.can(required);
      if (denied) {
        Toast.error(I18n.t('auth.noAccess'), I18n.t('auth.noAccessHint'));
        Router.navigate(Config.ROUTES.dashboard);
        return;
      }
      if (!Api.ONLINE) Toast.info(I18n.t('app.offlineTitle'), I18n.t('auth.serverRequired'));
    }

    if (shell) {
      Shell.init({
        breadcrumbs,
        activeNav: activeNav || page || 'dashboard'
      });
      I18n.apply();
    }

    Tabs.init();

    Events.on('locale:change', () => I18n.apply());
    Events.on('theme:change', () => {
      if (page === 'dashboard' && typeof DashboardPage !== 'undefined') {
        DashboardPage.renderCharts();
      }
    });

    const pageModules = {
      login: typeof LoginPage !== 'undefined' ? LoginPage : null,
      forgotPassword: typeof ForgotPasswordPage !== 'undefined' ? ForgotPasswordPage : null,
      resetPassword: typeof ResetPasswordPage !== 'undefined' ? ResetPasswordPage : null,
      dashboard: typeof DashboardPage !== 'undefined' ? DashboardPage : null,
      students: typeof StudentsPage !== 'undefined' ? StudentsPage : null,
      studentProfile: typeof StudentProfilePage !== 'undefined' ? StudentProfilePage : null,
      admissions: typeof AdmissionsPage !== 'undefined' ? AdmissionsPage : null,
      teachers: typeof TeachersPage !== 'undefined' ? TeachersPage : null,
      teacherProfile: typeof TeacherProfilePage !== 'undefined' ? TeacherProfilePage : null,
      classes: typeof ClassesPage !== 'undefined' ? ClassesPage : null,
      subjects: typeof SubjectsPage !== 'undefined' ? SubjectsPage : null,
      timetables: typeof TimetablesPage !== 'undefined' ? TimetablesPage : null,
      attendance: typeof AttendancePage !== 'undefined' ? AttendancePage : null,
      homework: typeof HomeworkPage !== 'undefined' ? HomeworkPage : null,
      exams: typeof ExamsPage !== 'undefined' ? ExamsPage : null,
      grades: typeof GradesPage !== 'undefined' ? GradesPage : null,
      certificates: typeof CertificatesPage !== 'undefined' ? CertificatesPage : null,
      behavior: typeof BehaviorPage !== 'undefined' ? BehaviorPage : null,
      health: typeof HealthPage !== 'undefined' ? HealthPage : null,
      finance: typeof FinancePage !== 'undefined' ? FinancePage : null,
      announcements: typeof AnnouncementsPage !== 'undefined' ? AnnouncementsPage : null,
      messages: typeof MessagesPage !== 'undefined' ? MessagesPage : null,
      notifications: typeof NotificationsPage !== 'undefined' ? NotificationsPage : null,
      library: typeof LibraryPage !== 'undefined' ? LibraryPage : null,
      transport: typeof TransportPage !== 'undefined' ? TransportPage : null,
      reports: typeof ReportsPage !== 'undefined' ? ReportsPage : null,
      aiCenter: typeof AICenterPage !== 'undefined' ? AICenterPage : null,
      users: typeof UsersPage !== 'undefined' ? UsersPage : null,
      roles: typeof RolesPage !== 'undefined' ? RolesPage : null,
      activityLogs: typeof ActivityLogsPage !== 'undefined' ? ActivityLogsPage : null,
      settings: typeof SettingsPage !== 'undefined' ? SettingsPage : null,
      backup: typeof BackupPage !== 'undefined' ? BackupPage : null,
      activities: typeof ActivitiesPage !== 'undefined' ? ActivitiesPage : null,
      archive: typeof ArchivePage !== 'undefined' ? ArchivePage : null,
      cafeteria: typeof CafeteriaPage !== 'undefined' ? CafeteriaPage : null,
      inventory: typeof InventoryPage !== 'undefined' ? InventoryPage : null,
      results: typeof ResultsPage !== 'undefined' ? ResultsPage : null,
      analytics: typeof AnalyticsPage !== 'undefined' ? AnalyticsPage : null,
      'digital-library': typeof DigitalLibraryPage !== 'undefined' ? DigitalLibraryPage : null,
      'events-management': typeof EventsManagementPage !== 'undefined' ? EventsManagementPage : null,
      events: typeof EventsPage !== 'undefined' ? EventsPage : null,
      'exam-results': typeof ExamResults !== 'undefined' ? ExamResults : null,
      facilities: typeof FacilitiesPage !== 'undefined' ? FacilitiesPage : null,
      'hr-attendance': typeof HrAttendancePage !== 'undefined' ? HrAttendancePage : null,
      'hr-payroll': typeof HrPayrollPage !== 'undefined' ? HrPayrollPage : null,
      'hr-performance': typeof HrPerformancePage !== 'undefined' ? HrPerformancePage : null,
      leaves: typeof LeavesPage !== 'undefined' ? LeavesPage : null,
      medical: typeof Medical !== 'undefined' ? Medical : null,
      'medical-records': typeof MedicalRecordsPage !== 'undefined' ? MedicalRecordsPage : null,
      meetings: typeof Meetings !== 'undefined' ? Meetings : null,
      'messages-internal': typeof MessagesInternal !== 'undefined' ? MessagesInternal
        : (typeof MessagesPage !== 'undefined' ? MessagesPage : null),
      'online-classes': typeof OnlineClassesPage !== 'undefined' ? OnlineClassesPage : null,
      'online-exams': typeof OnlineExams !== 'undefined' ? OnlineExams : null,
      'parent-communication': typeof ParentCommunication !== 'undefined' ? ParentCommunication : null,
      'parent-portal': typeof ParentPortalPage !== 'undefined' ? ParentPortalPage : null,
      'security-surveillance': typeof SecuritySurveillancePage !== 'undefined' ? SecuritySurveillancePage : null,
      surveys: typeof SurveysPage !== 'undefined' ? SurveysPage : null,
      'take-exam': typeof TakeExam !== 'undefined' ? TakeExam : null,
      'transport-advanced': typeof TransportAdvancedPage !== 'undefined' ? TransportAdvancedPage : null
    };

    const mod = pageModules[page];
    if (mod?.init) {
      try {
        mod.init();
        I18n.apply();
      } catch (err) {
        console.error('Page init error:', page, err);
      }
    } else if (page) {
      console.warn('No page module for:', page);
    }

    document.body.classList.add('app-ready');
  }
};
