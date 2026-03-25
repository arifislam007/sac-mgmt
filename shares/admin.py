from django.contrib import admin

from .models import Interest, ShareableLink


@admin.action(description='Mark as contacted')
def mark_contacted(modeladmin, request, queryset):
	queryset.update(status=Interest.STATUS_CONTACTED)


@admin.action(description='Mark as converted')
def mark_converted(modeladmin, request, queryset):
	queryset.update(status=Interest.STATUS_CONVERTED)


@admin.action(description='Mark as lost')
def mark_lost(modeladmin, request, queryset):
	queryset.update(status=Interest.STATUS_LOST)


@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
	list_display = ('student', 'donor_name', 'donor_email', 'interest_date', 'status')
	list_filter = ('status', 'interest_date')
	search_fields = ('student__name', 'donor_name', 'donor_email', 'donor_phone')
	actions = (mark_contacted, mark_converted, mark_lost)


@admin.register(ShareableLink)
class ShareableLinkAdmin(admin.ModelAdmin):
	list_display = ('student', 'unique_token', 'is_active', 'click_count', 'created_at', 'expires_at')
	list_filter = ('is_active', 'created_at')
	search_fields = ('student__name', 'unique_token')

# Register your models here.
