from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import DonorForm
from .models import Donor


def donor_list(request):
	search = request.GET.get('search', '')
	donor_type = request.GET.get('donor_type', '')
	country = request.GET.get('country', '')

	donors = Donor.objects.filter(is_active=True)
	if search:
		donors = donors.filter(Q(name__icontains=search) | Q(email__icontains=search) | Q(phone__icontains=search))
	if donor_type:
		donors = donors.filter(donor_type=donor_type)
	if country:
		donors = donors.filter(country__icontains=country)

	donors = donors.annotate(
		total_sponsored=Count('sponsorships'),
		total_amount=Sum('sponsorships__amount'),
	).prefetch_related('sponsorships__student')
	return render(request, 'donors/list.html', {'donors': donors, 'search': search, 'donor_type': donor_type, 'country': country})


def donor_detail(request, donor_id):
	donor = get_object_or_404(Donor, id=donor_id)
	sponsorships = donor.sponsorships.select_related('student').all()
	total_contribution = sponsorships.aggregate(Sum('amount'))['amount__sum'] or 0
	return render(
		request,
		'donors/detail.html',
		{
			'donor': donor,
			'sponsorships': sponsorships,
			'total_contribution': total_contribution,
		},
	)


@login_required
def donor_create(request):
	form = DonorForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		form.save()
		messages.success(request, 'Donor added successfully.')
		return redirect('donor_list')
	return render(request, 'donors/form.html', {'form': form, 'title': 'Add Donor'})


@login_required
def donor_edit(request, donor_id):
	donor = get_object_or_404(Donor, id=donor_id)
	form = DonorForm(request.POST or None, instance=donor)
	if request.method == 'POST' and form.is_valid():
		form.save()
		messages.success(request, 'Donor updated successfully.')
		return redirect('donor_detail', donor_id=donor.id)
	return render(request, 'donors/form.html', {'form': form, 'title': 'Edit Donor', 'donor': donor})
from django.shortcuts import render

# Create your views here.
