from django import forms

from .models import Donor


class DonorForm(forms.ModelForm):
    class Meta:
        model = Donor
        fields = [
            'name',
            'email',
            'phone',
            'address',
            'country',
            'donor_type',
            'notes',
            'is_active',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
