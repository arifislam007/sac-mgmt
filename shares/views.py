from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from donors.models import Donor
from sponsorships.models import Sponsorship
from students.models import Student

from .forms import InterestForm
from .models import Interest, ShareableLink


def public_share(request, token):
	share_link = get_object_or_404(ShareableLink, unique_token=token, is_active=True)
	if share_link.is_expired:
		messages.error(request, 'This share link has expired.')
		return redirect('home')

	ShareableLink.objects.filter(id=share_link.id).update(click_count=F('click_count') + 1)
	student = share_link.student

	form = InterestForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		interest = form.save(commit=False)
		interest.student = student
		interest.save()
		messages.success(request, 'Thank you for your interest. We will contact you soon.')
		return redirect('share_success')

	return render(request, 'shares/public_view.html', {'student': student, 'form': form, 'organization': 'Sombhabona'})


def share_success(request):
	return render(request, 'shares/success.html')


@login_required
def generate_share_link(request, student_id):
	student = get_object_or_404(Student, id=student_id, is_active=True)
	share_link = ShareableLink.objects.create(student=student, created_by=request.user)
	messages.success(request, f'Link generated: /share/{share_link.unique_token}/')
	return redirect('student_detail', student_id=student.id)


@login_required
def interest_list(request):
	status = request.GET.get('status', '')
	interests = Interest.objects.select_related('student').all()
	if status:
		interests = interests.filter(status=status)
	return render(request, 'interests/list.html', {'interests': interests, 'status': status})


@login_required
def interest_detail(request, interest_id):
	interest = get_object_or_404(Interest.objects.select_related('student'), id=interest_id)

	if request.method == 'POST':
		action = request.POST.get('action')
		follow_up_notes = request.POST.get('follow_up_notes', '')
		if follow_up_notes:
			interest.follow_up_notes = follow_up_notes

		if action == 'contacted':
			interest.status = Interest.STATUS_CONTACTED
			interest.save()
			messages.success(request, 'Interest marked as contacted.')
		elif action == 'lost':
			interest.status = Interest.STATUS_LOST
			interest.save()
			messages.success(request, 'Interest marked as lost.')
		elif action == 'convert':
			donor, _ = Donor.objects.get_or_create(
				email=interest.donor_email,
				defaults={
					'name': interest.donor_name,
					'phone': interest.donor_phone,
					'country': 'Bangladesh',
				},
			)
			student = interest.student
			if student.status == Student.STATUS_UNSPONSORED:
				Sponsorship.objects.create(
					student=student,
					donor=donor,
					amount=1500,
					currency='BDT',
					sponsorship_date=timezone.now().date(),
				)
				student.status = Student.STATUS_SPONSORED
				student.save(update_fields=['status', 'updated_at'])
			interest.status = Interest.STATUS_CONVERTED
			interest.save()
			messages.success(request, 'Interest converted into sponsorship.')

		return redirect('interest_detail', interest_id=interest.id)

	return render(request, 'interests/detail.html', {'interest': interest})
from django.shortcuts import render

# Create your views here.
