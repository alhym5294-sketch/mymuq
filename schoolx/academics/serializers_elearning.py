"""مسلسّلات نظام التعلم الإلكتروني."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.academics.models_elearning import (
    OnlineCourse, CourseEnrollment, CourseLesson, LessonProgress,
    OnlineAssignment, AssignmentQuestion, AssignmentSubmission,
    LiveSession, SessionAttendance
)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class OnlineCourseSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    difficulty_label = serializers.CharField(source='get_difficulty_display', read_only=True)
    instructor_name = serializers.CharField(source='instructor.full_name', read_only=True)
    lesson_count = serializers.SerializerMethodField()

    class Meta:
        model = OnlineCourse
        fields = ('id', 'title', 'description', 'status', 'status_label', 'difficulty',
                  'difficulty_label', 'thumbnail', 'duration_hours', 'price', 'instructor',
                  'instructor_name', 'category', 'tags', 'enrollment_count', 'rating',
                  'is_featured', 'lesson_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'difficulty_label', 'instructor_name',
                            'lesson_count', 'enrollment_count', 'rating', 'is_archived',
                            'created_at')

    def get_lesson_count(self, course):
        return course.lessons.count()


class CourseEnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = CourseEnrollment
        fields = ('id', 'course', 'course_title', 'student', 'student_name', 'status',
                  'status_label', 'enrolled_at', 'completed_at', 'progress', 'last_accessed')
        read_only_fields = ('id', 'course_title', 'student_name', 'status_label',
                            'enrolled_at', 'completed_at', 'last_accessed')


class CourseLessonSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)

    class Meta:
        model = CourseLesson
        fields = ('id', 'course', 'course_title', 'title', 'description', 'status',
                  'status_label', 'order', 'video_url', 'video_file', 'duration_minutes',
                  'resources', 'is_free')
        read_only_fields = ('id', 'course_title', 'status_label')


class LessonProgressSerializer(serializers.ModelSerializer):
    enrollment_id = serializers.IntegerField(source='enrollment.id', read_only=True)
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)

    class Meta:
        model = LessonProgress
        fields = ('id', 'enrollment', 'enrollment_id', 'lesson', 'lesson_title',
                  'is_completed', 'completed_at', 'watch_time_seconds', 'last_position')
        read_only_fields = ('id', 'enrollment_id', 'lesson_title', 'completed_at')


class OnlineAssignmentSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    type_label = serializers.CharField(source='get_assignment_type_display', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = OnlineAssignment
        fields = ('id', 'title', 'description', 'status', 'status_label', 'assignment_type',
                  'type_label', 'course', 'course_title', 'due_date', 'max_score',
                  'allow_late_submission', 'late_penalty', 'attempts_allowed',
                  'time_limit_minutes', 'shuffle_questions', 'show_results_immediately',
                  'question_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'type_label', 'course_title',
                            'question_count', 'is_archived', 'created_at')

    def get_question_count(self, assignment):
        return assignment.questions.count()


class AssignmentQuestionSerializer(serializers.ModelSerializer):
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    type_label = serializers.CharField(source='get_question_type_display', read_only=True)

    class Meta:
        model = AssignmentQuestion
        fields = ('id', 'assignment', 'assignment_title', 'question_text', 'question_type',
                  'type_label', 'order', 'points', 'options', 'explanation')
        read_only_fields = ('id', 'assignment_title', 'type_label')


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    graded_by_name = serializers.CharField(source='graded_by.full_name', read_only=True)

    class Meta:
        model = AssignmentSubmission
        fields = ('id', 'assignment', 'assignment_title', 'student', 'student_name',
                  'status', 'status_label', 'submitted_at', 'graded_at', 'graded_by',
                  'graded_by_name', 'score', 'feedback', 'answers', 'time_spent_seconds',
                  'attempt_number')
        read_only_fields = ('id', 'assignment_title', 'student_name', 'status_label',
                            'submitted_at', 'graded_at', 'graded_by_name')


class LiveSessionSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    instructor_name = serializers.CharField(source='instructor.full_name', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    attendance_count = serializers.SerializerMethodField()

    class Meta:
        model = LiveSession
        fields = ('id', 'title', 'description', 'status', 'status_label', 'course',
                  'course_title', 'instructor', 'instructor_name', 'scheduled_start',
                  'scheduled_end', 'actual_start', 'actual_end', 'meeting_url',
                  'meeting_id', 'password', 'max_participants', 'allow_recording',
                  'recording_url', 'attendance_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'instructor_name', 'course_title',
                            'actual_start', 'actual_end', 'attendance_count', 'is_archived',
                            'created_at')

    def get_attendance_count(self, session):
        return session.attendances.count()


class SessionAttendanceSerializer(serializers.ModelSerializer):
    session_title = serializers.CharField(source='session.title', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = SessionAttendance
        fields = ('id', 'session', 'session_title', 'student', 'student_name',
                  'joined_at', 'left_at', 'duration_minutes')
        read_only_fields = ('id', 'session_title', 'student_name', 'joined_at')
