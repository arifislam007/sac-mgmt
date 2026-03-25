from django import forms

from donors.models import Donor
from students.models import Student

from .models import Sponsorship


class SponsorshipForm(forms.ModelForm):
    class Meta:
        model = Sponsorship
        fields = [
            'student',
            'donor',
            'amount',
            'currency',
            'sponsorship_date',
            'end_date',
            'is_active',
            'is_recurring',
            'notes',
        ]
        widgets = {
            'sponsorship_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].queryset = Student.objects.filter(is_active=True, status=Student.STATUS_UNSPONSORED)
        self.fields['donor'].queryset = Donor.objects.filter(is_active=True)
        self.fields['amount'].initial = 1500
        self.fields['currency'].initial = 'BDT'


class BulkSponsorshipForm(forms.Form):
    donor = forms.ModelChoiceField(queryset=Donor.objects.filter(is_active=True))
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.filter(is_active=True, status=Student.STATUS_UNSPONSORED),
        widget=forms.CheckboxSelectMultiple,
    )
    sponsorship_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
