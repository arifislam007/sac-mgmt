from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from students.models import Student

from .forms import BulkSponsorshipForm, SponsorshipForm
from .models import Sponsorship


@login_required
def sponsorship_list(request):
	sponsorships = Sponsorship.objects.select_related('student', 'donor').all()
	status = request.GET.get('status', '')
	if status == 'active':
		sponsorships = sponsorships.filter(is_active=True)
	elif status == 'ended':
		sponsorships = sponsorships.filter(is_active=False)
	return render(request, 'sponsorships/list.html', {'sponsorships': sponsorships, 'status': status})


@login_required
def sponsorship_create(request):
	form = SponsorshipForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		sponsorship = form.save()
		if not sponsorship.is_active and not sponsorship.end_date:
			sponsorship.end_date = timezone.localdate()
			sponsorship.save(update_fields=['end_date', 'updated_at'])
		sponsorship.student.status = Student.STATUS_SPONSORED
		sponsorship.student.save(update_fields=['status', 'updated_at'])
		messages.success(request, 'Sponsorship created successfully.')
		return redirect('sponsorship_list')
	return render(request, 'sponsorships/create.html', {'form': form})


@login_required
def bulk_sponsorship(request):
	form = BulkSponsorshipForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		donor = form.cleaned_data['donor']
		students = form.cleaned_data['students']
		sponsorship_date = form.cleaned_data['sponsorship_date']
		notes = form.cleaned_data['notes']

		created_count = 0
		with transaction.atomic():
			for student in students:
				if student.status == Student.STATUS_SPONSORED:
					continue
				Sponsorship.objects.create(
					student=student,
					donor=donor,
					amount=1500,
					currency='BDT',
					sponsorship_date=sponsorship_date,
					notes=notes,
				)
				student.status = Student.STATUS_SPONSORED
				student.save(update_fields=['status', 'updated_at'])
				created_count += 1

		messages.success(request, f'Successfully sponsored {created_count} children.')
		return redirect('dashboard')
	return render(request, 'sponsorships/bulk.html', {'form': form})


@login_required
def sponsorship_history(request):
	sponsorships = Sponsorship.objects.select_related('student', 'donor').filter(is_active=False)
	return render(request, 'sponsorships/history.html', {'sponsorships': sponsorships})


@login_required
def sponsorship_unlink(request, sponsorship_id):
	if request.method != 'POST':
		messages.warning(request, 'Invalid request method for unlinking sponsorship.')
		return redirect('sponsorship_list')

	sponsorship = get_object_or_404(
		Sponsorship.objects.select_related('student', 'donor'),
		id=sponsorship_id,
		is_active=True,
	)

	sponsorship.is_active = False
	sponsorship.end_date = timezone.localdate()
	sponsorship.save(update_fields=['is_active', 'end_date', 'updated_at'])

	student = sponsorship.student
	has_other_active_sponsorship = Sponsorship.objects.filter(student=student, is_active=True).exists()
	if not has_other_active_sponsorship:
		student.status = Student.STATUS_UNSPONSORED
		student.save(update_fields=['status', 'updated_at'])

	messages.success(
		request,
		f'Sponsorship link removed for {student.name}. Donor information has been kept safely.',
	)
	return redirect('sponsorship_list')
from django.shortcuts import render

# Create your views here.
