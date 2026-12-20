from django.contrib import admin
from django.utils import timezone

from .models import Project, Membership, JoinRequest, IdAuditLog, LoginEvent


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    fields = ('project', 'role', 'status', 'joined_at')
    readonly_fields = ('joined_at',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('icon', 'name', 'code', 'url_prefix', 'auth_backend',
                    'requires_membership', 'is_active')
    list_filter = ('is_active', 'requires_membership', 'auth_backend')
    search_fields = ('name', 'name_en', 'code')
    prepopulated_fields = {'code': ('name',)}


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'project', 'role', 'status', 'joined_at')
    list_filter = ('project', 'role', 'status')
    search_fields = ('user__username', 'user__email', 'project__name')
    raw_id_fields = ('user', 'project')


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'project', 'status', 'created_at', 'reviewed_at')
    list_filter = ('status', 'project')
    search_fields = ('user__username', 'user__email', 'project__name')
    actions = ('approve_requests', 'reject_requests')

    def approve_requests(self, request, queryset):
        for jr in queryset.filter(status=JoinRequest.STATUS_PENDING):
            jr.status = JoinRequest.STATUS_APPROVED
            jr.reviewed_by = request.user
            jr.reviewed_at = timezone.now()
            jr.save()
            Membership.objects.get_or_create(
                user=jr.user, project=jr.project,
                defaults={'role': Membership.ROLE_MEMBER})
        self.message_user(request, f'تمت الموافقة على {queryset.count()} طلب')
    approve_requests.short_description = 'موافقة على الطلبات المحددة'

    def reject_requests(self, request, queryset):
        queryset.filter(status=JoinRequest.STATUS_PENDING).update(
            status=JoinRequest.STATUS_REJECTED,
            reviewed_by=request.user, reviewed_at=timezone.now())
        self.message_user(request, f'تم رفض {queryset.count()} طلب')
    reject_requests.short_description = 'رفض الطلبات المحددة'


@admin.register(IdAuditLog)
class IdAuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'actor', 'target_type', 'target_id', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('actor__username', 'action', 'target_id')
    readonly_fields = ('actor', 'action', 'target_type', 'target_id',
                       'details', 'ip_address', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ('username_attempted', 'success', 'ip_address', 'created_at')
    list_filter = ('success', 'created_at')
    search_fields = ('username_attempted', 'ip_address', 'user__username')
    readonly_fields = ('user', 'username_attempted', 'success',
                       'ip_address', 'user_agent', 'created_at')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False
