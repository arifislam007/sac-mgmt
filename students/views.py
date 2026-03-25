from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from openpyxl import load_workbook

from donors.models import Donor
from sponsorships.models import Sponsorship

from .forms import StudentBulkUploadForm, StudentForm
from .models import Student


def _normalize_header(value):
	return str(value or '').strip().lower().replace(' ', '_')


def _bool_from_cell(value, default=True):
	if value is None or value == '':
		return default
	if isinstance(value, bool):
		return value
	text = str(value).strip().lower()
	if text in {'1', 'true', 'yes', 'y'}:
		return True
	if text in {'0', 'false', 'no', 'n'}:
		return False
	return default


def _status_from_cell(value):
	text = str(value or '').strip().lower()
	if text in {Student.STATUS_SPONSORED, 'sponsored'}:
		return Student.STATUS_SPONSORED
	return Student.STATUS_UNSPONSORED


def student_list(request):
	status_filter = request.GET.get('status', '')
	search = request.GET.get('search', '')
	sort = request.GET.get('sort', 'name')

	students = Student.objects.filter(is_active=True)
	if status_filter in {Student.STATUS_SPONSORED, Student.STATUS_UNSPONSORED}:
		students = students.filter(status=status_filter)
	if search:
		students = students.filter(Q(name__icontains=search) | Q(class_name__icontains=search))

	sort_map = {
		'name': 'name',
		'date': '-created_at',
		'age': 'age',
	}
	students = students.order_by(sort_map.get(sort, 'name'))

	paginator = Paginator(students, 12)
	page_obj = paginator.get_page(request.GET.get('page'))

	return render(
		request,
		'students/list.html',
		{
			'page_obj': page_obj,
			'status_filter': status_filter,
			'search': search,
			'sort': sort,
		},
	)


def student_detail(request, student_id):
	student = get_object_or_404(Student, id=student_id, is_active=True)
	latest_sponsorship = student.sponsorships.filter(is_active=True).select_related('donor').first()
	sponsorship_history = student.sponsorships.select_related('donor').order_by('-sponsorship_date', '-id')
	return render(
		request,
		'students/detail.html',
		{
			'student': student,
			'latest_sponsorship': latest_sponsorship,
			'sponsorship_history': sponsorship_history,
		},
	)


@login_required
def student_create(request):
	form = StudentForm(request.POST or None, request.FILES or None)
	if request.method == 'POST' and form.is_valid():
		form.save()
		messages.success(request, 'Student added successfully.')
		return redirect('student_list')
	return render(request, 'students/form.html', {'form': form, 'title': 'Add Student'})


@login_required
def student_edit(request, student_id):
	student = get_object_or_404(Student, id=student_id)
	form = StudentForm(request.POST or None, request.FILES or None, instance=student)
	if request.method == 'POST' and form.is_valid():
		form.save()
		messages.success(request, 'Student updated successfully.')
		return redirect('student_detail', student_id=student.id)
	return render(request, 'students/form.html', {'form': form, 'title': 'Edit Student', 'student': student})


@login_required
def sponsor_child(request, student_id):
	student = get_object_or_404(Student, id=student_id, is_active=True)
	if student.status == Student.STATUS_SPONSORED:
		messages.warning(request, 'This child is already sponsored.')
		return redirect('student_detail', student_id=student.id)

	donors = Donor.objects.filter(is_active=True)
	if request.method == 'POST':
		donor = get_object_or_404(Donor, id=request.POST.get('donor'), is_active=True)
		Sponsorship.objects.create(
			student=student,
			donor=donor,
			amount=1500,
			currency='BDT',
		)
		student.status = Student.STATUS_SPONSORED
		student.save(update_fields=['status', 'updated_at'])
		messages.success(request, f'Successfully sponsored {student.name}.')
		return redirect('dashboard')

	return render(request, 'sponsorships/create.html', {'student': student, 'donors': donors})


@login_required
def student_bulk_upload(request):
	form = StudentBulkUploadForm(request.POST or None, request.FILES or None)
	if request.method == 'POST' and form.is_valid():
		workbook = load_workbook(form.cleaned_data['excel_file'], data_only=True)
		sheet = workbook.active

		headers = [_normalize_header(cell) for cell in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True), [])]
		required_columns = {'name', 'age', 'class_name', 'short_story'}
		if not required_columns.issubset(set(headers)):
			messages.error(
				request,
				'Required columns are missing. Needed: name, age, class_name, short_story.',
			)
			return render(request, 'students/bulk_upload.html', {'form': form})

		created_count = 0
		skipped_count = 0
		error_rows = []

		for row_index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
			row_data = {headers[i]: row[i] if i < len(row) else None for i in range(len(headers))}

			name = str(row_data.get('name') or '').strip()
			class_name = str(row_data.get('class_name') or '').strip()
			short_story = str(row_data.get('short_story') or '').strip()
			age_value = row_data.get('age')

			if not name and not class_name and not short_story and not age_value:
				continue

			try:
				age = int(age_value)
				if age <= 0:
					raise ValueError
			except (TypeError, ValueError):
				skipped_count += 1
				error_rows.append(f'Row {row_index}: invalid age.')
				continue

			if not name or not class_name or not short_story:
				skipped_count += 1
				error_rows.append(f'Row {row_index}: missing required data.')
				continue

			student = Student(
				name=name,
				age=age,
				date_of_birth=row_data.get('date_of_birth') or None,
				class_name=class_name,
				school=str(row_data.get('school') or '').strip(),
				short_story=short_story,
				status=_status_from_cell(row_data.get('status')),
				is_active=_bool_from_cell(row_data.get('is_active'), default=True),
			)
			student.save()
			created_count += 1

		if created_count:
			messages.success(request, f'Successfully uploaded {created_count} students.')
		if skipped_count:
			messages.warning(request, f'Skipped {skipped_count} row(s) due to data issues.')
		for item in error_rows[:10]:
			messages.warning(request, item)

		return redirect('student_list')

	return render(request, 'students/bulk_upload.html', {'form': form})
from django.shortcuts import render

# Create your views here.
