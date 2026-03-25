from django.contrib import admin

from .models import LedgerEntry


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
	list_display = ('entry_date', 'voucher_no', 'particulars', 'entry_type', 'amount', 'category', 'payment_method', 'created_by')
	list_filter = ('entry_type', 'category', 'payment_method', 'entry_date')
	search_fields = ('voucher_no', 'reference_id', 'particulars', 'notes')
	ordering = ('-entry_date', '-id')
