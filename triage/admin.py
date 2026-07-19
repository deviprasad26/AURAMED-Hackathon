from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from .models import UserProfile, SignUpRequest


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = "Clinical Profile"
    fields = ("role", "unit", "phone", "is_active_clinician")


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ("username", "email", "first_name", "last_name", "get_role", "is_active", "date_joined")
    list_filter = ("is_active", "is_staff", "profile__role")

    def get_role(self, obj):
        try:
            return obj.profile.get_role_display()
        except UserProfile.DoesNotExist:
            return "—"
    get_role.short_description = "Role"


@admin.register(SignUpRequest)
class SignUpRequestAdmin(admin.ModelAdmin):
    list_display  = ("full_name", "email", "role", "unit", "status_badge", "submitted_at")
    list_filter   = ("status", "role")
    readonly_fields = ("full_name", "email", "role", "unit", "phone", "message", "submitted_at")
    fields        = ("full_name", "email", "role", "unit", "phone", "message", "submitted_at", "status")
    ordering      = ("-submitted_at",)

    def status_badge(self, obj):
        colors = {"pending": "#b7791f", "approved": "#0a7c3e", "rejected": "#c0172b"}
        bg     = {"pending": "#fff3c4", "approved": "#dcfce7", "rejected": "#fde8ea"}
        return format_html(
            '<span style="background:{};color:{};padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700">{}</span>',
            bg.get(obj.status, "#eee"), colors.get(obj.status, "#333"),
            obj.get_status_display()
        )
    status_badge.short_description = "Status"


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.site_header = "AuraMed AI — Admin"
admin.site.site_title  = "AuraMed Admin"
admin.site.index_title = "User & Platform Management"
