from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'name',
            'age',
            'date_of_birth',
            'class_name',
            'school',
            'short_story',
            'picture',
            'status',
            'is_active',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'short_story': forms.Textarea(attrs={'rows': 4}),
        }


class StudentBulkUploadForm(forms.Form):
    excel_file = forms.FileField(
        help_text='Upload .xlsx file. Header row is required.',
    )

    def clean_excel_file(self):
        excel_file = self.cleaned_data['excel_file']
        file_name = excel_file.name.lower()
        if not file_name.endswith('.xlsx'):
            raise forms.ValidationError('Only .xlsx Excel files are supported.')
        return excel_file
