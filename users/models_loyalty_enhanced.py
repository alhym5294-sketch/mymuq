"""
IRAQ GYM - Enhanced Loyalty System Models
Models for streaks, referrals, challenges, and tier benefits
"""
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from decimal import Decimal

User = get_user_model()


class AttendanceStreak(models.Model):
    """تتبع سلسلة الحضور (Streak)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='attendance_streak', verbose_name='المستخدم')
    current_streak = models.PositiveIntegerField(default=0, verbose_name='السلسلة الحالية')
    longest_streak = models.PositiveIntegerField(default=0, verbose_name='أطول سلسلة')
    last_attendance_date = models.DateField(blank=True, null=True, verbose_name='تاريخ آخر حضور')
    streak_start_date = models.DateField(blank=True, null=True, verbose_name='تاريخ بدء السلسلة')
    total_streak_days = models.PositiveIntegerField(default=0, verbose_name='إجمالي أيام السلسلة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'سلسلة الحضور'
        verbose_name_plural = 'سلاسل الحضور'
    
    def __str__(self):
        return f'{self.user.username} - {self.current_streak} يوم'
    
    def update_streak(self, attendance_date):
        """تحديث السلسلة بناءً على الحضور"""
        if not self.last_attendance_date:
            # أول حضور
            self.current_streak = 1
            self.streak_start_date = attendance_date
            self.last_attendance_date = attendance_date
        else:
            days_diff = (attendance_date - self.last_attendance_date).days
            
            if days_diff == 1:
                # حضور متتالي
                self.current_streak += 1
                self.last_attendance_date = attendance_date
            elif days_diff > 1:
                # كسر السلسلة
                if self.current_streak > self.longest_streak:
                    self.longest_streak = self.current_streak
                self.current_streak = 1
                self.streak_start_date = attendance_date
                self.last_attendance_date = attendance_date
        
        self.total_streak_days += 1
        self.save()
        
        # مكافأة السلسلة
        self.award_streak_bonus()
    
    def award_streak_bonus(self):
        """منح مكافأة السلسلة"""
        from .models import LoyaltyPoints
        
        try:
            loyalty = self.user.loyalty_points
            # مكافآت: 7 أيام = 50 نقطة، 30 يوم = 200 نقطة، 90 يوم = 500 نقطة
            if self.current_streak == 7:
                loyalty.add_points(50, 'مكافأة سلسلة 7 أيام')
            elif self.current_streak == 30:
                loyalty.add_points(200, 'مكافأة سلسلة 30 يوم')
            elif self.current_streak == 90:
                loyalty.add_points(500, 'مكافأة سلسلة 90 يوم')
        except LoyaltyPoints.DoesNotExist:
            pass


class Referral(models.Model):
    """نظام الإحالة (Referral System)"""
    referrer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_made', verbose_name='المحيل')
    referred_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_received', verbose_name='المحال')
    referral_code = models.CharField(max_length=20, unique=True, verbose_name='كود الإحالة')
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'قيد الانتظار'),
            ('completed', 'مكتمل'),
            ('rewarded', 'تمت المكافأة'),
        ],
        default='pending',
        verbose_name='الحالة'
    )
    points_awarded = models.PositiveIntegerField(default=0, verbose_name='النقاط الممنوحة')
    reward_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ المكافأة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'إحالة'
        verbose_name_plural = 'الإحالات'
        unique_together = ['referrer', 'referred_user']
    
    def __str__(self):
        return f'{self.referrer.username} أحال {self.referred_user.username}'
    
    def complete_referral(self):
        """إكمال الإحالة ومنح المكافأة"""
        if self.status == 'pending':
            self.status = 'completed'
            self.save()
    
    def award_referral_bonus(self):
        """منح مكافأة الإحالة"""
        from .models import LoyaltyPoints
        
        if self.status == 'completed' and not self.points_awarded:
            try:
                # المحيل يحصل على 100 نقطة
                referrer_loyalty = self.referrer.loyalty_points
                referrer_loyalty.add_points(100, f'مكافأة إحالة: {self.referred_user.username}')
                
                # المحال يحصل على 50 نقطة
                referred_loyalty = self.referred_user.loyalty_points
                referred_loyalty.add_points(50, 'مكافأة التسجيل بكود إحالة')
                
                self.points_awarded = 150
                self.status = 'rewarded'
                self.reward_date = timezone.now()
                self.save()
            except LoyaltyPoints.DoesNotExist:
                pass


class LoyaltyChallenge(models.Model):
    """تحديات الولاء"""
    CHALLENGE_TYPES = [
        ('attendance', 'تحدي الحضور'),
        ('workout', 'تحدي التمرين'),
        ('progress', 'تحدي التقدم'),
        ('social', 'تحدي اجتماعي'),
    ]
    
    DIFFICULTY_LEVELS = [
        ('easy', 'سهل'),
        ('medium', 'متوسط'),
        ('hard', 'صعب'),
        ('extreme', 'صعب جداً'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='اسم التحدي')
    description = models.TextField(verbose_name='الوصف')
    challenge_type = models.CharField(max_length=20, choices=CHALLENGE_TYPES, verbose_name='نوع التحدي')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_LEVELS, default='medium', verbose_name='الصعوبة')
    points_reward = models.PositiveIntegerField(verbose_name='نقاط المكافأة')
    target_value = models.PositiveIntegerField(verbose_name='الهدف')
    current_value = models.PositiveIntegerField(default=0, verbose_name='القيمة الحالية')
    start_date = models.DateTimeField(verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(verbose_name='تاريخ الانتهاء')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    participants = models.ManyToManyField(User, through='ChallengeParticipation', related_name='challenges', verbose_name='المشاركون')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'تحدي ولاء'
        verbose_name_plural = 'تحديات الولاء'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.name} - {self.get_difficulty_display()}'
    
    def is_completed(self, user):
        """التحقق من إكمال التحدي"""
        participation = self.participations.filter(user=user).first()
        if participation:
            return participation.is_completed
        return False


class ChallengeParticipation(models.Model):
    """مشاركة التحدي"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    challenge = models.ForeignKey(LoyaltyChallenge, on_delete=models.CASCADE, related_name='participations', verbose_name='التحدي')
    progress = models.PositiveIntegerField(default=0, verbose_name='التقدم')
    is_completed = models.BooleanField(default=False, verbose_name='مكتمل')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    points_awarded = models.PositiveIntegerField(default=0, verbose_name='النقاط الممنوحة')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الانضمام')
    
    class Meta:
        verbose_name = 'مشاركة تحدي'
        verbose_name_plural = 'مشاركات التحدي'
        unique_together = ['user', 'challenge']
    
    def __str__(self):
        return f'{self.user.username} - {self.challenge.name}'
    
    def update_progress(self, value):
        """تحديث التقدم"""
        if not self.is_completed:
            self.progress += value
            if self.progress >= self.challenge.target_value:
                self.complete_challenge()
            else:
                self.save()
    
    def complete_challenge(self):
        """إكمال التحدي"""
        if not self.is_completed:
            self.is_completed = True
            self.completed_at = timezone.now()
            self.points_awarded = self.challenge.points_reward
            self.save()
            
            # منح النقاط
            from .models import LoyaltyPoints
            try:
                loyalty = self.user.loyalty_points
                loyalty.add_points(self.points_awarded, f'إكمال تحدي: {self.challenge.name}')
            except LoyaltyPoints.DoesNotExist:
                pass


class TierBenefit(models.Model):
    """مزايا المستويات"""
    TIER_CHOICES = [
        ('bronze', 'برونزي'),
        ('silver', 'فضي'),
        ('gold', 'ذهبي'),
        ('platinum', 'بلاتيني'),
        ('diamond', 'ماسي'),
    ]
    
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, verbose_name='المستوى')
    benefit_name = models.CharField(max_length=100, verbose_name='اسم الميزة')
    benefit_description = models.TextField(verbose_name='وصف الميزة')
    benefit_type = models.CharField(
        max_length=20,
        choices=[
            ('discount', 'خصم'),
            ('access', 'وصول'),
            ('service', 'خدمة'),
            ('bonus', 'مكافأة'),
        ],
        verbose_name='نوع الميزة'
    )
    value = models.CharField(max_length=100, blank=True, null=True, verbose_name='القيمة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'ميزة مستوى'
        verbose_name_plural = 'مزايا المستويات'
        ordering = ['tier', 'benefit_name']
    
    def __str__(self):
        return f'{self.get_tier_display()} - {self.benefit_name}'


class UserTierHistory(models.Model):
    """تاريخ مستويات المستخدم"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tier_history', verbose_name='المستخدم')
    old_tier = models.CharField(max_length=20, blank=True, null=True, verbose_name='المستوى القديم')
    new_tier = models.CharField(max_length=20, verbose_name='المستوى الجديد')
    promotion_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الترقية')
    points_at_promotion = models.PositiveIntegerField(verbose_name='النقاط عند الترقية')
    
    class Meta:
        verbose_name = 'تاريخ مستوى'
        verbose_name_plural = 'تاريخ المستويات'
        ordering = ['-promotion_date']
    
    def __str__(self):
        return f'{self.user.username} - {self.old_tier} → {self.new_tier}'
