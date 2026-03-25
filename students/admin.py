from django.contrib import admin
from django.utils.html import format_html

from .models import Student


@admin.action(description='Mark selected students as sponsored')
def mark_sponsored(modeladmin, request, queryset):
	queryset.update(status=Student.STATUS_SPONSORED)


@admin.action(description='Mark selected students as unsponsored')
def mark_unsponsored(modeladmin, request, queryset):
	queryset.update(status=Student.STATUS_UNSPONSORED)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
	list_display = ('photo_thumb', 'name', 'age', 'class_name', 'status', 'created_at')
	list_filter = ('status', 'class_name', 'created_at')
	search_fields = ('name', 'class_name', 'school')
	actions = (mark_sponsored, mark_unsponsored)

	def photo_thumb(self, obj):
		if not obj.picture:
			return '-'
		return format_html('<img src="{}" width="45" height="45" style="object-fit:cover;border-radius:4px;"/>', obj.picture.url)

	photo_thumb.short_description = 'Photo'

# Register your models here.
