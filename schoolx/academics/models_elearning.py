"""نماذج نظام التعلم الإلكتروني."""
from django.db import models
from django.contrib.auth import get_user_model

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel

User = get_user_model()


class OnlineCourse(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """دورة تعليمية أونلاين."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        PUBLISHED = 'published', 'منشورة'
        ARCHIVED = 'archived', 'مؤرشفة'

    class Difficulty(models.TextChoices):
        BEGINNER = 'beginner', 'مبتدئ'
        INTERMEDIATE = 'intermediate', 'متوسط'
        ADVANCED = 'advanced', 'متقدم'

    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    difficulty = models.CharField('الصعوبة', max_length=20, choices=Difficulty.choices,
                                   default=Difficulty.BEGINNER)
    thumbnail = models.ImageField('الصورة المصغرة', upload_to='courses/thumbnails/',
                                  null=True, blank=True)
    duration_hours = models.PositiveIntegerField('المدة (ساعة)', default=0)
    price = models.DecimalField('السعر', max_digits=10, decimal_places=2, default=0)
    instructor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                    related_name='taught_courses', verbose_name='المعلم')
    category = models.CharField('الفئة', max_length=100, blank=True)
    tags = models.JSONField('الوسوم', default=list, blank=True)
    enrollment_count = models.PositiveIntegerField('عدد المسجلين', default=0)
    rating = models.FloatField('التقييم', default=0)
    is_featured = models.BooleanField('مميز', default=False)

    class Meta:
        verbose_name = 'دورة أونلاين'
        verbose_name_plural = 'الدورات الأونلاين'
        db_table = 'academics_online_course'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'status', 'category'],
                                name='idx_course_status_category')]

    def __str__(self):
        return self.title


class CourseEnrollment(TimeStampedModel):
    """تسجيل طالب في دورة."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        COMPLETED = 'completed', 'مكتمل'
        DROPPED = 'dropped', 'منسح'

    course = models.ForeignKey(OnlineCourse, on_delete=models.CASCADE,
                               related_name='enrollments', verbose_name='الدورة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='course_enrollments', verbose_name='الطالب')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.ACTIVE)
    enrolled_at = models.DateTimeField('تاريخ التسجيل', auto_now_add=True)
    completed_at = models.DateTimeField('تاريخ الإكمال', null=True, blank=True)
    progress = models.PositiveIntegerField('التقدم (%)', default=0)
    last_accessed = models.DateTimeField('آخر وصول', null=True, blank=True)

    class Meta:
        verbose_name = 'تسجيل دورة'
        verbose_name_plural = 'تسجيلات الدورات'
        db_table = 'academics_course_enrollment'
        ordering = ['-enrolled_at']
        constraints = [
            models.UniqueConstraint(fields=['course', 'student'], name='uniq_course_student'),
        ]

    def __str__(self):
        return f'{self.student} in {self.course}'


class CourseLesson(TimeStampedModel):
    """درس ضمن دورة."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        PUBLISHED = 'published', 'منشور'

    course = models.ForeignKey(OnlineCourse, on_delete=models.CASCADE,
                                related_name='lessons', verbose_name='الدورة')
    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف', blank=True)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    order = models.PositiveIntegerField('الترتيب', default=0)
    video_url = models.URLField('رابط الفيديو', blank=True)
    video_file = models.FileField('ملف الفيديو', upload_to='courses/videos/',
                                   null=True, blank=True)
    duration_minutes = models.PositiveIntegerField('المدة (دقيقة)', default=0)
    resources = models.JSONField('الموارد', default=list, blank=True)
    is_free = models.BooleanField('مجاني', default=False)

    class Meta:
        verbose_name = 'درس'
        verbose_name_plural = 'الدروس'
        db_table = 'academics_course_lesson'
        ordering = ['course', 'order']
        constraints = [
            models.UniqueConstraint(fields=['course', 'order'], name='uniq_course_lesson_order'),
        ]

    def __str__(self):
        return f'{self.course} - {self.title}'


class LessonProgress(TimeStampedModel):
    """تقدم الطالب في درس."""

    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE,
                                   related_name='lesson_progress', verbose_name='التسجيل')
    lesson = models.ForeignKey(CourseLesson, on_delete=models.CASCADE,
                               related_name='student_progress', verbose_name='الدرس')
    is_completed = models.BooleanField('مكتمل', default=False)
    completed_at = models.DateTimeField('تاريخ الإكمال', null=True, blank=True)
    watch_time_seconds = models.PositiveIntegerField('وقت المشاهدة (ثانية)', default=0)
    last_position = models.PositiveIntegerField('آخر موضع (ثانية)', default=0)

    class Meta:
        verbose_name = 'تقدم درس'
        verbose_name_plural = 'تقدم الدروس'
        db_table = 'academics_lesson_progress'
        ordering = ['enrollment', 'lesson']
        constraints = [
            models.UniqueConstraint(fields=['enrollment', 'lesson'], name='uniq_enrollment_lesson'),
        ]

    def __str__(self):
        return f'{self.enrollment.student} - {self.lesson}'


class OnlineAssignment(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """واجب إلكتروني."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        PUBLISHED = 'published', 'منشور'
        CLOSED = 'closed', 'مغلق'

    class AssignmentType(models.TextChoices):
        QUIZ = 'quiz', 'اختبار'
        HOMEWORK = 'homework', 'واجب منزلي'
    PROJECT = 'project', 'مشروع'

    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    assignment_type = models.CharField('نوع الواجب', max_length=20, choices=AssignmentType.choices,
                                       default=AssignmentType.HOMEWORK)
    course = models.ForeignKey(OnlineCourse, on_delete=models.CASCADE, null=True, blank=True,
                               related_name='assignments', verbose_name='الدورة')
    due_date = models.DateTimeField('تاريخ الاستحقاق', null=True, blank=True)
    max_score = models.PositiveIntegerField('الدرجة العظمى', default=100)
    allow_late_submission = models.BooleanField('السماح بالتسجيل المتأخر', default=False)
    late_penalty = models.PositiveIntegerField('عقوبة التأخير (%)', default=0)
    attempts_allowed = models.PositiveIntegerField('المحاولات المسموحة', default=1)
    time_limit_minutes = models.PositiveIntegerField('الحد الزمني (دقيقة)', null=True, blank=True)
    shuffle_questions = models.BooleanField('خلط الأسئلة', default=False)
    show_results_immediately = models.BooleanField('إظهار النتائج فوراً', default=False)

    class Meta:
        verbose_name = 'واجب إلكتروني'
        verbose_name_plural = 'الواجبات الإلكترونية'
        db_table = 'academics_online_assignment'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'status', 'assignment_type'],
                                name='idx_assignment_status_type')]

    def __str__(self):
        return self.title


class AssignmentQuestion(TimeStampedModel):
    """سؤال في واجب إلكتروني."""

    class QuestionType(models.TextChoices):
        MULTIPLE_CHOICE = 'multiple_choice', 'اختيار من متعدد'
        TRUE_FALSE = 'true_false', 'صح/خطأ'
        SHORT_ANSWER = 'short_answer', 'إجابة قصيرة'
        ESSAY = 'essay', 'مقال'

    assignment = models.ForeignKey(OnlineAssignment, on_delete=models.CASCADE,
                                    related_name='questions', verbose_name='الواجب')
    question_text = models.TextField('نص السؤال')
    question_type = models.CharField('نوع السؤال', max_length=20, choices=QuestionType.choices,
                                     default=QuestionType.MULTIPLE_CHOICE)
    order = models.PositiveIntegerField('الترتيب', default=0)
    points = models.PositiveIntegerField('النقاط', default=1)
    options = models.JSONField('الخيارات', default=list, blank=True)
    correct_answer = models.JSONField('الإجابة الصحيحة', default=dict, blank=True)
    explanation = models.TextField('الشرح', blank=True)

    class Meta:
        verbose_name = 'سؤال واجب'
        verbose_name_plural = 'أسئلة الواجبات'
        db_table = 'academics_assignment_question'
        ordering = ['assignment', 'order']

    def __str__(self):
        return f'{self.assignment} - Q{self.order}'


class AssignmentSubmission(TimeStampedModel):
    """تسليم واجب إلكتروني."""

    class Status(models.TextChoices):
        SUBMITTED = 'submitted', 'مُسلّم'
        GRADED = 'graded', 'مُصحح'
        RETURNED = 'returned', 'مُرجع'

    assignment = models.ForeignKey(OnlineAssignment, on_delete=models.CASCADE,
                                   related_name='submissions', verbose_name='الواجب')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='assignment_submissions', verbose_name='الطالب')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.SUBMITTED)
    submitted_at = models.DateTimeField('تاريخ التسليم', auto_now_add=True)
    graded_at = models.DateTimeField('تاريخ التصحيح', null=True, blank=True)
    graded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                  related_name='graded_submissions', verbose_name='صحح بواسطة')
    score = models.DecimalField('الدرجة', max_digits=10, decimal_places=2, null=True, blank=True)
    feedback = models.TextField('التغذية الراجعة', blank=True)
    answers = models.JSONField('الإجابات', default=dict)
    time_spent_seconds = models.PositiveIntegerField('الوقت المستغرق (ثانية)', default=0)
    attempt_number = models.PositiveIntegerField('رقم المحاولة', default=1)

    class Meta:
        verbose_name = 'تسليم واجب'
        verbose_name_plural = 'تسليمات الواجبات'
        db_table = 'academics_assignment_submission'
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.student} - {self.assignment}'


class LiveSession(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """جلسة مباشرة (محاضرة أونلاين)."""

    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'مجدول'
    LIVE = 'live', 'مباشر'
    ENDED = 'ended', 'انتهت'
    CANCELED = 'canceled', 'ملغاة'

    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف', blank=True)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.SCHEDULED)
    course = models.ForeignKey(OnlineCourse, on_delete=models.CASCADE, null=True, blank=True,
                               related_name='live_sessions', verbose_name='الدورة')
    instructor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                    related_name='hosted_sessions', verbose_name='المعلم')
    scheduled_start = models.DateTimeField('البداية المجدولة')
    scheduled_end = models.DateTimeField('النهاية المجدولة')
    actual_start = models.DateTimeField('البداية الفعلية', null=True, blank=True)
    actual_end = models.DateTimeField('النهاية الفعلية', null=True, blank=True)
    meeting_url = models.URLField('رابط الاجتماع', blank=True)
    meeting_id = models.CharField('معرف الاجتماع', max_length=100, blank=True)
    password = models.CharField('كلمة المرور', max_length=50, blank=True)
    max_participants = models.PositiveIntegerField('الحد الأقصى للمشاركين', null=True, blank=True)
    allow_recording = models.BooleanField('السماح بالتسجيل', default=False)
    recording_url = models.URLField('رابط التسجيل', blank=True)

    class Meta:
        verbose_name = 'جلسة مباشرة'
        verbose_name_plural = 'الجلسات المباشرة'
        db_table = 'academics_live_session'
        ordering = ['-scheduled_start']
        indexes = [models.Index(fields=['school', 'status', 'scheduled_start'],
                                name='idx_session_status_start')]

    def __str__(self):
        return self.title


class SessionAttendance(TimeStampedModel):
    """حضور جلسة مباشرة."""

    session = models.ForeignKey(LiveSession, on_delete=models.CASCADE,
                                related_name='attendances', verbose_name='الجلسة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='session_attendances', verbose_name='الطالب')
    joined_at = models.DateTimeField('وقت الانضمام', auto_now_add=True)
    left_at = models.DateTimeField('وقت المغادرة', null=True, blank=True)
    duration_minutes = models.PositiveIntegerField('المدة (دقيقة)', default=0)

    class Meta:
        verbose_name = 'حضور جلسة'
        verbose_name_plural = 'حضور الجلسات'
        db_table = 'academics_session_attendance'
        ordering = ['session', 'joined_at']

    def __str__(self):
        return f'{self.student} in {self.session}'
