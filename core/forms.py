from django import forms

from .models import LedgerEntry


class LedgerEntryForm(forms.ModelForm):
    class Meta:
        model = LedgerEntry
        fields = [
            'entry_date',
            'voucher_no',
            'reference_id',
            'particulars',
            'category',
            'entry_type',
            'amount',
            'payment_method',
            'notes',
        ]
        widgets = {
            'entry_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }
