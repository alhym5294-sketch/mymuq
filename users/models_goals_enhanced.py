"""
IRAQ GYM - Goals and Habits System Models
Models for personal goals, habit tracking, performance points, and leaderboards
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class PersonalGoal(models.Model):
    """الأهداف الشخصية"""
    GOAL_TYPES = [
        ('weight_loss', 'خسارة وزن'),
        ('weight_gain', 'زيادة وزن'),
        ('muscle_gain', 'زيادة عضلات'),
        ('body_fat', 'نسبة دهون'),
        ('strength', 'قوة'),
        ('endurance', 'تحمل'),
        ('flexibility', 'مرونة'),
        ('custom', 'مخصص'),
    ]
    
    STATUS_CHOICES = [
        ('not_started', 'لم يبدأ'),
        ('in_progress', 'قيد التقدم'),
        ('paused', 'متوقف'),
        ('completed', 'مكتمل'),
        ('abandoned', 'مهجور'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='personal_goals', verbose_name='المستخدم')
    title = models.CharField(max_length=200, verbose_name='عنوان الهدف')
    description = models.TextField(verbose_name='الوصف')
    goal_type = models.CharField(max_length=20, choices=GOAL_TYPES, verbose_name='نوع الهدف')
    target_value = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='القيمة المستهدفة')
    current_value = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='القيمة الحالية')
    unit = models.CharField(max_length=20, verbose_name='الوحدة', help_text='مثال: كجم، %، ساعة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    target_date = models.DateField(verbose_name='تاريخ الهدف')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started', verbose_name='الحالة')
    progress_percentage = models.PositiveIntegerField(default=0, verbose_name='نسبة التقدم %')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'هدف شخصي'
        verbose_name_plural = 'الأهداف الشخصية'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.title} - {self.progress_percentage}%'
    
    def update_progress(self, new_value):
        """تحديث التقدم"""
        self.current_value = new_value
        if self.target_value > 0:
            self.progress_percentage = min(int((new_value / self.target_value) * 100), 100)
        
        if self.progress_percentage >= 100:
            self.status = 'completed'
        elif self.progress_percentage > 0:
            self.status = 'in_progress'
        
        self.save()
    
    def get_days_remaining(self):
        """عدد الأيام المتبقية"""
        if self.target_date:
            remaining = (self.target_date - timezone.now().date()).days
            return max(remaining, 0)
        return 0


class Habit(models.Model):
    """العادات"""
    FREQUENCY_CHOICES = [
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='habits', verbose_name='المستخدم')
    name = models.CharField(max_length=100, verbose_name='اسم العادة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='daily', verbose_name='التكرار')
    target_days = models.PositiveIntegerField(default=1, verbose_name='عدد الأيام المستهدفة')
    icon = models.CharField(max_length=50, blank=True, null=True, verbose_name='الأيقونة')
    color = models.CharField(max_length=7, default='#4CAF50', verbose_name='اللون')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'عادة'
        verbose_name_plural = 'العادات'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.name} - {self.get_frequency_display()}'
    
    def get_current_streak(self):
        """الحصول على السلسلة الحالية"""
        streak = 0
        today = timezone.now().date()
        
        for i in range(365):  # تحقق من آخر سنة
            check_date = today - timezone.timedelta(days=i)
            check_count = self.habit_logs.filter(date=check_date).count()
            
            if check_count > 0:
                streak += 1
            else:
                break
        
        return streak
    
    def get_completion_rate(self, period_days=30):
        """معدل الإكمال"""
        from datetime import timedelta
        start_date = timezone.now().date() - timedelta(days=period_days)
        completed_days = self.habit_logs.filter(date__gte=start_date).count()
        return (completed_days / period_days) * 100


class HabitLog(models.Model):
    """سجل العادات"""
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='habit_logs', verbose_name='العادة')
    date = models.DateField(verbose_name='التاريخ')
    completed = models.BooleanField(default=True, verbose_name='مكتمل')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'سجل عادة'
        verbose_name_plural = 'سجلات العادات'
        unique_together = ['habit', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.habit.name} - {self.date}'


class PerformancePoint(models.Model):
    """نقاط الأداء"""
    POINT_TYPES = [
        ('workout', 'تمرين'),
        ('attendance', 'حضور'),
        ('goal_progress', 'تقدم هدف'),
        ('habit_completion', 'إكمال عادة'),
        ('challenge', 'تحدي'),
        ('social', 'اجتماعي'),
        ('bonus', 'مكافأة'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='performance_points', verbose_name='المستخدم')
    points = models.IntegerField(verbose_name='النقاط')
    point_type = models.CharField(max_length=20, choices=POINT_TYPES, verbose_name='نوع النقاط')
    reason = models.CharField(max_length=200, verbose_name='السبب')
    related_object_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف الكائن المرتبط')
    related_object_type = models.CharField(max_length=50, blank=True, null=True, verbose_name='نوع الكائن المرتبط')
    earned_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الكسب')
    
    class Meta:
        verbose_name = 'نقطة أداء'
        verbose_name_plural = 'نقاط الأداء'
        ordering = ['-earned_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.points} ({self.get_point_type_display()})'
    
    @classmethod
    def award_points(cls, user, points, point_type, reason, related_object=None):
        """منح نقاط الأداء"""
        obj = cls.objects.create(
            user=user,
            points=points,
            point_type=point_type,
            reason=reason
        )
        
        if related_object:
            obj.related_object_id = related_object.id
            obj.related_object_type = related_object.__class__.__name__
            obj.save()
        
        return obj


class Leaderboard(models.Model):
    """جداول الصدارة"""
    LEADERBOARD_TYPES = [
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
        ('all_time', 'على مدار الزمن'),
        ('category', 'فئة'),
    ]
    
    CATEGORIES = [
        ('attendance', 'الحضور'),
        ('workout', 'التمارين'),
        ('progress', 'التقدم'),
        ('points', 'النقاط'),
        ('habits', 'العادات'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='اسم الجدول')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    leaderboard_type = models.CharField(max_length=20, choices=LEADERBOARD_TYPES, verbose_name='نوع الجدول')
    category = models.CharField(max_length=20, choices=CATEGORIES, blank=True, null=True, verbose_name='الفئة')
    start_date = models.DateField(blank=True, null=True, verbose_name='تاريخ البدء')
    end_date = models.DateField(blank=True, null=True, verbose_name='تاريخ الانتهاء')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    max_participants = models.PositiveIntegerField(blank=True, null=True, verbose_name='أقصى عدد مشاركين')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'جدول صدارة'
        verbose_name_plural = 'جداول الصدارة'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.name} - {self.get_leaderboard_type_display()}'
    
    def get_top_users(self, limit=10):
        """الحصول على أفضل المستخدمين"""
        entries = self.entries.all().order_by('-score')[:limit]
        return [entry.user for entry in entries]


class LeaderboardEntry(models.Model):
    """إدخالات جدول الصدارة"""
    leaderboard = models.ForeignKey(Leaderboard, on_delete=models.CASCADE, related_name='entries', verbose_name='جدول الصدارة')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    score = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='النقاط')
    rank = models.PositiveIntegerField(blank=True, null=True, verbose_name='الترتيب')
    previous_rank = models.PositiveIntegerField(blank=True, null=True, verbose_name='الترتيب السابق')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'إدخال جدول صدارة'
        verbose_name_plural = 'إدخالات جدول الصدارة'
        unique_together = ['leaderboard', 'user']
        ordering = ['-score']
    
    def __str__(self):
        return f'{self.user.username} - {self.score} نقطة'
    
    def update_rank(self):
        """تحديث الترتيب"""
        entries = self.leaderboard.entries.all().order_by('-score')
        for index, entry in enumerate(entries, start=1):
            entry.previous_rank = entry.rank
            entry.rank = index
            entry.save()
    
    def get_rank_change(self):
        """الحصول على تغيير الترتيب"""
        if self.previous_rank:
            return self.previous_rank - self.rank
        return 0


class WeeklyChallenge(models.Model):
    """التحدي الأسبوعي"""
    name = models.CharField(max_length=100, verbose_name='اسم التحدي')
    description = models.TextField(verbose_name='الوصف')
    challenge_type = models.CharField(
        max_length=20,
        choices=[
            ('workout_count', 'عدد التمارين'),
            ('attendance', 'الحضور'),
            ('weight_goal', 'هدف وزن'),
            ('habit', 'عادة'),
        ],
        verbose_name='نوع التحدي'
    )
    target_value = models.PositiveIntegerField(verbose_name='القيمة المستهدفة')
    points_reward = models.PositiveIntegerField(verbose_name='نقاط المكافأة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    participants = models.ManyToManyField(User, through='WeeklyChallengeParticipation', related_name='weekly_challenges', verbose_name='المشاركون')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'تحدي أسبوعي'
        verbose_name_plural = 'التحديات الأسبوعية'
        ordering = ['-start_date']
    
    def __str__(self):
        return f'{self.name} - {self.start_date}'


class WeeklyChallengeParticipation(models.Model):
    """مشاركة التحدي الأسبوعي"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    challenge = models.ForeignKey(WeeklyChallenge, on_delete=models.CASCADE, related_name='participations', verbose_name='التحدي')
    progress = models.PositiveIntegerField(default=0, verbose_name='التقدم')
    is_completed = models.BooleanField(default=False, verbose_name='مكتمل')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    points_awarded = models.PositiveIntegerField(default=0, verbose_name='النقاط الممنوحة')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الانضمام')
    
    class Meta:
        verbose_name = 'مشاركة تحدي أسبوعي'
        verbose_name_plural = 'مشاركات التحدي الأسبوعي'
        unique_together = ['user', 'challenge']
    
    def __str__(self):
        return f'{self.user.username} - {self.challenge.name}'
