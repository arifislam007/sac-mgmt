from django import forms

from .models import Interest


class InterestForm(forms.ModelForm):
    class Meta:
        model = Interest
        fields = ['donor_name', 'donor_email', 'donor_phone', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3}),
        }
