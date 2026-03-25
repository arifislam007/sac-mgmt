from django.contrib import admin

from .models import Sponsorship


@admin.action(description='Deactivate selected sponsorships')
def deactivate_sponsorships(modeladmin, request, queryset):
	queryset.update(is_active=False)


@admin.register(Sponsorship)
class SponsorshipAdmin(admin.ModelAdmin):
	list_display = ('student', 'donor', 'amount', 'sponsorship_date', 'is_active')
	list_filter = ('is_active', 'sponsorship_date')
	search_fields = ('student__name', 'donor__name', 'donor__email')
	actions = (deactivate_sponsorships,)

# Register your models here.
