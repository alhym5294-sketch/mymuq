from django.db import models
from accounts.models import User


class Review(models.Model):
    """نظام التقييم الثنائي"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]  # 1-5 نجوم

    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_reviews', verbose_name='المقيّم')
    rated_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_reviews', verbose_name='المقيّم')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقييم')
    comment = models.TextField(blank=True, null=True, verbose_name='التعليق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التقييم')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقييم'
        verbose_name_plural = 'التقييمات'
        unique_together = ['reviewer', 'rated_user']
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reviewer.username} -> {self.rated_user.username}: {self.rating}/5'

    def save(self, *args, **kwargs):
        """حفظ التقييم مع تحديث تقييم المستخدم"""
        super().save(*args, **kwargs)

        # تحديث تقييم المستخدم المقيّم
        if self.rated_user.account_type == 'trainer':
            from coaches.models import TrainerProfile
            trainer_profile = getattr(self.rated_user, 'trainer_profile', None)
            if trainer_profile:
                trainer_profile.update_rating()

        # إضافة نقاط ولاء للتقييم
        if self.reviewer.account_type == 'trainee':
            from .models import LoyaltyPoints
            loyalty, created = LoyaltyPoints.objects.get_or_create(user=self.reviewer)
            loyalty.add_points(2, reason='تقييم مدرب')
