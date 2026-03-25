from django.contrib import admin

from .models import Donor


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):
	list_display = ('name', 'email', 'country', 'donor_type', 'created_at')
	list_filter = ('donor_type', 'country', 'created_at')
	search_fields = ('name', 'email', 'phone')

# Register your models here.
