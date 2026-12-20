"""مسلسّلات الأنظمة الإضافية."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.extras.models import (Badge, Challenge, Complaint, Equipment,
                                EquipmentRental, Feedback, FeedbackQuestion,
                                FeedbackSurvey, GamificationPoint,
                                GamificationReward, PointsTransaction, StudentBadge)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class GamificationPointSerializer(_SchoolCreateSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = GamificationPoint
        fields = ('id', 'student', 'student_name', 'total_points', 'level', 'created_at')
        read_only_fields = ('id', 'student_name', 'created_at')


class PointsTransactionSerializer(_SchoolCreateSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    transaction_type_label = serializers.CharField(source='get_transaction_type_display',
                                                   read_only=True)

    class Meta:
        model = PointsTransaction
        fields = ('id', 'student', 'student_name', 'transaction_type',
                  'transaction_type_label', 'points', 'description',
                  'related_to', 'related_id', 'created_at')
        read_only_fields = ('id', 'student_name', 'transaction_type_label', 'created_at')


class BadgeSerializer(_SchoolCreateSerializer):
    rarity_label = serializers.CharField(source='get_rarity_display', read_only=True)

    class Meta:
        model = Badge
        fields = ('id', 'name', 'description', 'icon', 'rarity', 'rarity_label',
                  'points_required', 'is_active', 'created_at')
        read_only_fields = ('id', 'rarity_label', 'created_at')


class StudentBadgeSerializer(_SchoolCreateSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    badge_name = serializers.CharField(source='badge.name', read_only=True)

    class Meta:
        model = StudentBadge
        fields = ('id', 'student', 'student_name', 'badge', 'badge_name',
                  'earned_at', 'is_displayed', 'created_at')
        read_only_fields = ('id', 'student_name', 'badge_name', 'earned_at', 'created_at')


class ChallengeSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    challenge_type_label = serializers.CharField(source='get_challenge_type_display',
                                                 read_only=True)

    class Meta:
        model = Challenge
        fields = ('id', 'name', 'description', 'status', 'status_label',
                  'challenge_type', 'challenge_type_label', 'start_date', 'end_date',
                  'points_reward', 'target_value', 'max_participants', 'created_at')
        read_only_fields = ('id', 'status_label', 'challenge_type_label', 'created_at')


class RewardSerializer(_SchoolCreateSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = GamificationReward
        fields = ('id', 'name', 'description', 'category', 'category_label',
                  'points_cost', 'quantity_available', 'is_limited', 'is_active',
                  'created_at')
        read_only_fields = ('id', 'category_label', 'created_at')


class EquipmentSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Equipment
        fields = ('id', 'name', 'code', 'category', 'quantity', 'status',
                  'status_label', 'location', 'purchase_date', 'unit_price', 'created_at')
        read_only_fields = ('id', 'status_label', 'created_at')


class EquipmentRentalSerializer(_SchoolCreateSerializer):
    equipment_name = serializers.CharField(source='equipment.name', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = EquipmentRental
        fields = ('id', 'equipment', 'equipment_name', 'student', 'student_name',
                  'renter_name', 'start_date', 'end_date', 'returned_at', 'status',
                  'status_label', 'deposit_amount', 'notes', 'created_at')
        read_only_fields = ('id', 'equipment_name', 'student_name', 'status_label',
                            'created_at')


class FeedbackSurveySerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    questions_count = serializers.SerializerMethodField()

    class Meta:
        model = FeedbackSurvey
        fields = ('id', 'title', 'description', 'status', 'status_label',
                  'start_date', 'end_date', 'target_audience', 'questions_count',
                  'created_at')
        read_only_fields = ('id', 'status_label', 'questions_count', 'created_at')

    def get_questions_count(self, obj):
        return obj.questions.count()


class FeedbackQuestionSerializer(_SchoolCreateSerializer):
    survey_title = serializers.CharField(source='survey.title', read_only=True)
    question_type_label = serializers.CharField(source='get_question_type_display',
                                                read_only=True)

    class Meta:
        model = FeedbackQuestion
        fields = ('id', 'survey', 'survey_title', 'question_text', 'question_type',
                  'question_type_label', 'options', 'order', 'is_required', 'created_at')
        read_only_fields = ('id', 'survey_title', 'question_type_label', 'created_at')


class FeedbackSerializer(_SchoolCreateSerializer):
    survey_title = serializers.CharField(source='survey.title', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = Feedback
        fields = ('id', 'survey', 'survey_title', 'student', 'student_name',
                  'respondent_name', 'rating', 'comment', 'answers', 'submitted_at',
                  'created_at')
        read_only_fields = ('id', 'survey_title', 'student_name', 'created_at')


class ComplaintSerializer(_SchoolCreateSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    priority_label = serializers.CharField(source='get_priority_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = Complaint
        fields = ('id', 'title', 'description', 'category', 'category_label',
                  'priority', 'priority_label', 'status', 'status_label',
                  'student', 'student_name', 'reported_by', 'resolution',
                  'resolved_at', 'created_at')
        read_only_fields = ('id', 'category_label', 'priority_label', 'status_label',
                            'student_name', 'resolved_at', 'created_at')
