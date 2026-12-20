"""مسلسّلات نظام المكافآت والنقاط."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.wellness.models_gamification import (
    PointsSystem, StudentPoints, PointsTransaction, Badge, StudentBadge,
    Reward, RewardRedemption, Leaderboard, LeaderboardEntry, Challenge, ChallengeParticipation
)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class PointsSystemSerializer(_SchoolCreateSerializer):
    class Meta:
        model = PointsSystem
        fields = ('id', 'name', 'description', 'points_per_attendance', 'points_per_assignment',
                  'points_per_exam', 'points_per_achievement', 'deduction_for_absence',
                  'deduction_for_late', 'level_1_threshold', 'level_2_threshold',
                  'level_3_threshold', 'level_4_threshold', 'level_5_threshold',
                  'is_active', 'is_archived', 'created_at')
        read_only_fields = ('id', 'is_archived', 'created_at')


class StudentPointsSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    class_name = serializers.CharField(source='student.enrollment__school_class__label', read_only=True)

    class Meta:
        model = StudentPoints
        fields = ('id', 'student', 'student_name', 'class_name', 'total_points',
                  'available_points', 'spent_points', 'current_level', 'level_progress')
        read_only_fields = ('id', 'student_name', 'class_name', 'total_points',
                            'spent_points', 'current_level', 'level_progress')


class PointsTransactionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    type_label = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = PointsTransaction
        fields = ('id', 'student', 'student_name', 'transaction_type', 'type_label',
                  'points', 'description', 'related_to', 'related_id', 'created_at')
        read_only_fields = ('id', 'student_name', 'type_label', 'created_at')


class BadgeSerializer(_SchoolCreateSerializer):
    rarity_label = serializers.CharField(source='get_rarity_display', read_only=True)
    awarded_count = serializers.SerializerMethodField()

    class Meta:
        model = Badge
        fields = ('id', 'name', 'description', 'icon', 'rarity', 'rarity_label',
                  'points_required', 'conditions', 'is_active', 'awarded_count',
                  'is_archived', 'created_at')
        read_only_fields = ('id', 'rarity_label', 'awarded_count', 'is_archived', 'created_at')

    def get_awarded_count(self, badge):
        return badge.awarded_to.count()


class StudentBadgeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    badge_name = serializers.CharField(source='badge.name', read_only=True)
    badge_icon = serializers.ImageField(source='badge.icon', read_only=True)
    badge_rarity = serializers.CharField(source='badge.rarity', read_only=True)

    class Meta:
        model = StudentBadge
        fields = ('id', 'student', 'student_name', 'badge', 'badge_name', 'badge_icon',
                  'badge_rarity', 'earned_at', 'is_displayed')
        read_only_fields = ('id', 'student_name', 'badge_name', 'badge_icon',
                            'badge_rarity', 'earned_at')


class RewardSerializer(_SchoolCreateSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    redemption_count = serializers.SerializerMethodField()

    class Meta:
        model = Reward
        fields = ('id', 'name', 'description', 'category', 'category_label', 'image',
                  'points_cost', 'quantity_available', 'is_active', 'is_limited',
                  'redemption_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'category_label', 'redemption_count', 'is_archived', 'created_at')

    def get_redemption_count(self, reward):
        return reward.redemptions.count()


class RewardRedemptionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    reward_name = serializers.CharField(source='reward.name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.full_name', read_only=True)

    class Meta:
        model = RewardRedemption
        fields = ('id', 'student', 'student_name', 'reward', 'reward_name', 'status',
                  'status_label', 'points_spent', 'processed_by', 'processed_by_name',
                  'processed_at', 'notes', 'created_at')
        read_only_fields = ('id', 'student_name', 'reward_name', 'status_label',
                            'processed_by_name', 'processed_at', 'created_at')


class LeaderboardSerializer(_SchoolCreateSerializer):
    period_label = serializers.CharField(source='get_period_display', read_only=True)
    entry_count = serializers.SerializerMethodField()

    class Meta:
        model = Leaderboard
        fields = ('id', 'name', 'period', 'period_label', 'start_date', 'end_date',
                  'is_active', 'entry_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'period_label', 'entry_count', 'is_archived', 'created_at')

    def get_entry_count(self, leaderboard):
        return leaderboard.entries.count()


class LeaderboardEntrySerializer(serializers.ModelSerializer):
    leaderboard_name = serializers.CharField(source='leaderboard.name', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    class_name = serializers.CharField(source='student.enrollment__school_class__label', read_only=True)

    class Meta:
        model = LeaderboardEntry
        fields = ('id', 'leaderboard', 'leaderboard_name', 'student', 'student_name',
                  'class_name', 'points', 'rank')
        read_only_fields = ('id', 'leaderboard_name', 'student_name', 'class_name')


class ChallengeSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    type_label = serializers.CharField(source='get_challenge_type_display', read_only=True)
    badge_name = serializers.CharField(source='badge_reward.name', read_only=True)
    participation_count = serializers.SerializerMethodField()

    class Meta:
        model = Challenge
        fields = ('id', 'name', 'description', 'status', 'status_label', 'challenge_type',
                  'type_label', 'start_date', 'end_date', 'points_reward', 'badge_reward',
                  'badge_name', 'target_value', 'conditions', 'max_participants',
                  'participation_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'type_label', 'badge_name',
                            'participation_count', 'is_archived', 'created_at')

    def get_participation_count(self, challenge):
        return challenge.participations.count()


class ChallengeParticipationSerializer(serializers.ModelSerializer):
    challenge_name = serializers.CharField(source='challenge.name', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ChallengeParticipation
        fields = ('id', 'challenge', 'challenge_name', 'student', 'student_name',
                  'status', 'status_label', 'current_value', 'joined_at', 'completed_at')
        read_only_fields = ('id', 'challenge_name', 'student_name', 'status_label',
                            'joined_at', 'completed_at')
