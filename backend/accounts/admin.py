from django.contrib import admin

from .models import SecurityEvent, User
from .operations import operate


class OperationsSite(admin.AdminSite):
    def password_change(self, request, extra_context=None):
        from django.http import HttpResponseRedirect
        return HttpResponseRedirect("/settings")


site = OperationsSite(name="operations")
site.site_header = "Finora account operations"
site.disable_action("delete_selected")


class ReadOnly(admin.ModelAdmin):
    list_display_links = None

    def lookup_allowed(self, lookup, value, request=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        from django.urls import path
        return [path("", self.admin_site.admin_view(self.changelist_view),
                     name=f"{self.opts.app_label}_{self.opts.model_name}_changelist")]


@admin.register(User, site=site)
class Accounts(ReadOnly):
    list_display = ("id", "is_active", "is_staff", "email_verified")
    search_fields = ("=id",)
    actions = ("activate", "suspend", "revoke")

    def has_operate_permission(self, request):
        return request.user.has_perm("accounts.change_user")

    def get_queryset(self, request):
        rows = super().get_queryset(request)
        return rows if request.user.is_superuser else rows.filter(is_staff=False, is_superuser=False)

    @admin.action(permissions=["operate"])
    def activate(self, request, queryset):
        operate(request.user, queryset.values_list("pk", flat=True), "activate")

    @admin.action(permissions=["operate"])
    def suspend(self, request, queryset):
        operate(request.user, queryset.values_list("pk", flat=True), "suspend")

    @admin.action(permissions=["operate"])
    def revoke(self, request, queryset):
        operate(request.user, queryset.values_list("pk", flat=True), "revoke")


@admin.register(SecurityEvent, site=site)
class Events(ReadOnly):
    list_display = ("created", "action", "actor_id", "subject_id")
    ordering = ("-created",)
