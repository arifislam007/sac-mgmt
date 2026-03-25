import csv
import calendar
from datetime import date
from io import BytesIO
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, DecimalField, F, Q, Sum, Value, When
from django.core.mail import EmailMessage
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .forms import LedgerEntryForm
from .models import LedgerEntry
from shares.models import Interest
from sponsorships.models import Sponsorship
from students.models import Student
from donors.models import Donor


ORG_ADDRESS_LINE = 'House: 40, Road: 33, Block: E, Mirpur: 12, Dhaka: 1216'
MONTH_CHOICES = [
	(1, 'January'),
	(2, 'February'),
	(3, 'March'),
	(4, 'April'),
	(5, 'May'),
	(6, 'June'),
	(7, 'July'),
	(8, 'August'),
	(9, 'September'),
	(10, 'October'),
	(11, 'November'),
	(12, 'December'),
]


def _parse_ledger_filters(request):
	today = timezone.localdate()
	period = request.GET.get('period', 'custom').strip().lower()
	if period not in {'monthly', 'yearly', 'custom'}:
		period = 'custom'

	try:
		year = int(request.GET.get('year', today.year))
	except (TypeError, ValueError):
		year = today.year

	try:
		month = int(request.GET.get('month', today.month))
	except (TypeError, ValueError):
		month = today.month

	if month < 1 or month > 12:
		month = today.month

	from_date_str = request.GET.get('from_date', '').strip()
	to_date_str = request.GET.get('to_date', '').strip()
	from_date = None
	to_date = None

	if period == 'monthly':
		last_day = calendar.monthrange(year, month)[1]
		from_date = date(year, month, 1)
		to_date = date(year, month, last_day)
		from_date_str = from_date.isoformat()
		to_date_str = to_date.isoformat()
	elif period == 'yearly':
		from_date = date(year, 1, 1)
		to_date = date(year, 12, 31)
		from_date_str = from_date.isoformat()
		to_date_str = to_date.isoformat()
	else:
		if from_date_str:
			try:
				from_date = date.fromisoformat(from_date_str)
			except ValueError:
				from_date = None
				from_date_str = ''
		if to_date_str:
			try:
				to_date = date.fromisoformat(to_date_str)
			except ValueError:
				to_date = None
				to_date_str = ''

	return {
		'period': period,
		'year': year,
		'month': month,
		'from_date': from_date,
		'to_date': to_date,
		'from_date_str': from_date_str,
		'to_date_str': to_date_str,
		'today': today,
	}


def _get_ledger_data(request):
	filters = _parse_ledger_filters(request)
	category = request.GET.get('category', '').strip()
	entry_type = request.GET.get('entry_type', '').strip()
	search = request.GET.get('q', '').strip()

	entries_qs = LedgerEntry.objects.select_related('created_by').all()
	if filters['from_date']:
		entries_qs = entries_qs.filter(entry_date__gte=filters['from_date'])
	if filters['to_date']:
		entries_qs = entries_qs.filter(entry_date__lte=filters['to_date'])
	if category:
		entries_qs = entries_qs.filter(category=category)
	if entry_type:
		entries_qs = entries_qs.filter(entry_type=entry_type)
	if search:
		entries_qs = entries_qs.filter(
			Q(voucher_no__icontains=search)
			| Q(reference_id__icontains=search)
			| Q(particulars__icontains=search)
			| Q(notes__icontains=search)
		)

	base_qs = LedgerEntry.objects.all()
	if filters['from_date']:
		opening_qs = base_qs.filter(entry_date__lt=filters['from_date'])
	else:
		opening_qs = base_qs.none()

	signed_expr = Case(
		When(entry_type=LedgerEntry.TYPE_CREDIT, then=F('amount')),
		When(entry_type=LedgerEntry.TYPE_DEBIT, then=F('amount') * Value(-1)),
		default=Value(0),
		output_field=DecimalField(max_digits=12, decimal_places=2),
	)

	opening_balance = opening_qs.aggregate(balance=Sum(signed_expr))['balance'] or Decimal('0.00')
	ordered_entries = list(entries_qs.order_by('entry_date', 'id'))

	running_balance = opening_balance
	for item in ordered_entries:
		if item.entry_type == LedgerEntry.TYPE_CREDIT:
			running_balance += item.amount
		else:
			running_balance -= item.amount
		item.running_balance = running_balance

	period_credit = entries_qs.filter(entry_type=LedgerEntry.TYPE_CREDIT).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
	period_debit = entries_qs.filter(entry_type=LedgerEntry.TYPE_DEBIT).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
	closing_balance = opening_balance + period_credit - period_debit

	filter_context = {
		'period': filters['period'],
		'year': filters['year'],
		'month': filters['month'],
		'from_date': filters['from_date_str'],
		'to_date': filters['to_date_str'],
		'category': category,
		'entry_type': entry_type,
		'q': search,
	}

	year_choices = list(range(filters['today'].year - 5, filters['today'].year + 1))
	year_choices.sort(reverse=True)

	return {
		'entries': ordered_entries,
		'filters': filter_context,
		'opening_balance': opening_balance,
		'period_credit': period_credit,
		'period_debit': period_debit,
		'closing_balance': closing_balance,
		'ledger_categories': LedgerEntry.CATEGORY_CHOICES,
		'ledger_types': LedgerEntry.ENTRY_TYPE_CHOICES,
		'month_choices': MONTH_CHOICES,
		'year_choices': year_choices,
	}


def _number_to_words(value):
	ones = [
		'zero',
		'one',
		'two',
		'three',
		'four',
		'five',
		'six',
		'seven',
		'eight',
		'nine',
		'ten',
		'eleven',
		'twelve',
		'thirteen',
		'fourteen',
		'fifteen',
		'sixteen',
		'seventeen',
		'eighteen',
		'nineteen',
	]
	tens = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']

	def convert(n):
		if n < 20:
			return ones[n]
		if n < 100:
			return tens[n // 10] + ('' if n % 10 == 0 else f' {ones[n % 10]}')
		if n < 1000:
			return ones[n // 100] + ' hundred' + ('' if n % 100 == 0 else f' {convert(n % 100)}')
		if n < 1_000_000:
			return convert(n // 1000) + ' thousand' + ('' if n % 1000 == 0 else f' {convert(n % 1000)}')
		if n < 1_000_000_000:
			return convert(n // 1_000_000) + ' million' + ('' if n % 1_000_000 == 0 else f' {convert(n % 1_000_000)}')
		return str(n)

	try:
		number = int(Decimal(value))
	except (TypeError, ValueError):
		number = 0

	return convert(number).title()


def _build_receipt_pdf(sponsorship, receipt_no, issue_date, donation_month, donation_type, quantity, amount_in_words, payment_method):
	buffer = BytesIO()
	pdf = canvas.Canvas(buffer, pagesize=A4)
	width, height = A4
	y = height - 50

	pdf.setFont('Helvetica-Bold', 18)
	pdf.drawString(40, y, 'Donation Receipt')
	y -= 26
	pdf.setFont('Helvetica', 12)
	pdf.drawString(40, y, f'Receipt No: {receipt_no}')
	pdf.drawRightString(width - 40, y, f'Date: {issue_date.strftime("%d/%m/%Y")}')
	y -= 22
	pdf.drawString(40, y, f'Donation Month: {donation_month}')
	y -= 20
	pdf.drawString(40, y, f'Donation Type: {donation_type}')
	y -= 30
	pdf.drawString(40, y, f'Received with Thanks from: {sponsorship.donor.name}')
	y -= 20
	pdf.drawString(40, y, f'Address: {sponsorship.donor.address or "Dhaka"}')
	pdf.drawRightString(width - 40, y, f'Contact: {sponsorship.donor.phone or "-"}')
	y -= 20
	pdf.drawString(40, y, f'No. Of Quantity: {quantity}')
	pdf.drawRightString(width - 40, y, f'Amount: {sponsorship.amount} {sponsorship.currency}')
	y -= 20
	pdf.drawString(40, y, f'In Word: {amount_in_words}')
	y -= 24
	pdf.drawString(40, y, f'Payment Method: {payment_method.replace("_", " ").title()}')
	y -= 30
	pdf.line(40, y, 230, y)
	pdf.line(width - 230, y, width - 40, y)
	y -= 16
	pdf.drawString(90, y, 'Signature of Donor')
	pdf.drawString(width - 195, y, 'Signature of Recipient')
	y -= 28
	pdf.setFont('Helvetica', 10)
	pdf.drawString(40, y, ORG_ADDRESS_LINE)

	pdf.showPage()
	pdf.save()
	buffer.seek(0)
	return buffer.getvalue()


def _build_acknowledgement_pdf(sponsorship, reference_no, issue_date, donation_rows, total_amount):
	buffer = BytesIO()
	pdf = canvas.Canvas(buffer, pagesize=A4)
	width, height = A4
	y = height - 50

	pdf.setFont('Helvetica-Bold', 18)
	pdf.drawString(40, y, 'Acknowledgement Letter')
	y -= 24
	pdf.setFont('Helvetica', 11)
	pdf.drawString(40, y, f'Reference: {reference_no}')
	pdf.drawRightString(width - 40, y, f'Date: {issue_date.strftime("%d/%m/%Y")}')
	y -= 18
	pdf.drawString(40, y, ORG_ADDRESS_LINE)
	y -= 24
	pdf.drawString(40, y, f'Dear {sponsorship.donor.name},')
	y -= 18
	pdf.drawString(40, y, 'Warm greetings from Sombhabona.')
	y -= 18
	pdf.drawString(40, y, 'This letter gratefully acknowledges the donations under Sponsor a Child program.')
	y -= 24
	pdf.setFont('Helvetica-Bold', 11)
	pdf.drawString(40, y, 'Donation Date')
	pdf.drawString(180, y, 'Donation Year')
	pdf.drawString(320, y, 'Received Amount')
	pdf.drawString(460, y, 'Type')
	y -= 10
	pdf.line(40, y, width - 40, y)
	y -= 14
	pdf.setFont('Helvetica', 10)

	for row in donation_rows:
		if y < 110:
			pdf.showPage()
			y = height - 60
			pdf.setFont('Helvetica', 10)
		pdf.drawString(40, y, row['donation_date'].strftime('%d %b %Y'))
		pdf.drawString(180, y, row['donation_year'])
		pdf.drawString(320, y, f"{row['amount']} {row['currency']}")
		pdf.drawString(460, y, row['donation_type'])
		y -= 16

	if y < 120:
		pdf.showPage()
		y = height - 60
		pdf.setFont('Helvetica', 10)
	pdf.line(40, y, width - 40, y)
	y -= 18
	pdf.setFont('Helvetica-Bold', 11)
	pdf.drawString(320, y, f'Total: {total_amount} {sponsorship.currency}')
	y -= 24
	pdf.setFont('Helvetica', 10)
	pdf.drawString(40, y, 'With sincere prayers and heartfelt appreciation.')
	y -= 18
	pdf.drawString(40, y, 'Sombhabona')

	pdf.showPage()
	pdf.save()
	buffer.seek(0)
	return buffer.getvalue()


def _parse_period_filters(request):
	today = timezone.localdate()
	period = request.GET.get('period', 'monthly')
	if period not in {'monthly', 'yearly'}:
		period = 'monthly'

	try:
		year = int(request.GET.get('year', today.year))
	except (TypeError, ValueError):
		year = today.year

	try:
		month = int(request.GET.get('month', today.month))
	except (TypeError, ValueError):
		month = today.month

	if month < 1 or month > 12:
		month = today.month

	donor_type = request.GET.get('donor_type', '')
	if donor_type not in {'', Donor.TYPE_INDIVIDUAL, Donor.TYPE_ORGANIZATION}:
		donor_type = ''

	donor_id = request.GET.get('donor', '')

	return {
		'period': period,
		'year': year,
		'month': month,
		'donor_type': donor_type,
		'donor_id': donor_id,
		'today': today,
	}


def _apply_accounting_filters(queryset, filters):
	queryset = queryset.filter(sponsorship_date__year=filters['year'])
	if filters['period'] == 'monthly':
		queryset = queryset.filter(sponsorship_date__month=filters['month'])

	if filters['donor_type']:
		queryset = queryset.filter(donor__donor_type=filters['donor_type'])

	if filters['donor_id']:
		queryset = queryset.filter(donor_id=filters['donor_id'])

	return queryset


def home(request):
	featured_students = Student.objects.filter(
		is_active=True,
		status=Student.STATUS_UNSPONSORED,
	).order_by('?')[:6]

	context = {
		'featured_students': featured_students,
		'total_sponsored': Student.objects.filter(status=Student.STATUS_SPONSORED, is_active=True).count(),
		'total_waiting': Student.objects.filter(status=Student.STATUS_UNSPONSORED, is_active=True).count(),
	}
	return render(request, 'home.html', context)


def about(request):
	return render(request, 'about.html')


def contact(request):
	if request.method == 'POST':
		messages.success(request, 'Thank you. We received your message and will contact you soon.')
	return render(request, 'contact.html')


@login_required
def dashboard(request):
	today = timezone.localdate()
	active_sponsorships = Sponsorship.objects.filter(is_active=True)

	total_students = Student.objects.filter(is_active=True).count()
	total_donors = Donor.objects.filter(is_active=True).count()
	sponsored = Student.objects.filter(status=Student.STATUS_SPONSORED, is_active=True).count()
	unsponsored = Student.objects.filter(status=Student.STATUS_UNSPONSORED, is_active=True).count()
	total_collected = active_sponsorships.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	monthly_amount = active_sponsorships.filter(
		sponsorship_date__year=today.year,
		sponsorship_date__month=today.month,
	).aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	yearly_amount = active_sponsorships.filter(
		sponsorship_date__year=today.year,
	).aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	pending_interests = Interest.objects.filter(status=Interest.STATUS_PENDING).count()
	recent_sponsorships = Sponsorship.objects.select_related('student', 'donor').order_by('-created_at')[:10]

	return render(
		request,
		'dashboard.html',
		{
			'total_students': total_students,
			'total_donors': total_donors,
			'sponsored': sponsored,
			'unsponsored': unsponsored,
			'total_collected': total_collected,
			'monthly_amount': monthly_amount,
			'yearly_amount': yearly_amount,
			'pending_interests': pending_interests,
			'recent_sponsorships': recent_sponsorships,
		},
	)


@login_required
def export_data(request):
	response = HttpResponse(content_type='text/csv')
	response['Content-Disposition'] = 'attachment; filename="sponsorship_export.csv"'

	writer = csv.writer(response)
	writer.writerow(['Student', 'Donor', 'Amount', 'Currency', 'Date', 'Active'])
	for s in Sponsorship.objects.select_related('student', 'donor').all().order_by('-created_at'):
		writer.writerow([s.student.name, s.donor.name, s.amount, s.currency, s.sponsorship_date, s.is_active])
	return response


@login_required
def accounting_index(request):
	filters = _parse_period_filters(request)
	queryset = Sponsorship.objects.select_related('student', 'donor').order_by('-sponsorship_date', '-id')
	queryset = _apply_accounting_filters(queryset, filters)

	total_amount = queryset.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	total_entries = queryset.count()
	active_total = queryset.filter(is_active=True).aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	by_donor = queryset.values('donor__id', 'donor__name', 'donor__donor_type').annotate(
		total_entries=Count('id'),
		total_amount=Sum('amount'),
	).order_by('donor__name')

	year_choices = list(range(filters['today'].year - 5, filters['today'].year + 1))
	year_choices.sort(reverse=True)

	return render(
		request,
		'accounting/index.html',
		{
			'sponsorships': queryset,
			'total_amount': total_amount,
			'total_entries': total_entries,
			'active_total': active_total,
			'by_donor': by_donor,
			'donors': Donor.objects.filter(is_active=True).order_by('name'),
			'filters': filters,
			'year_choices': year_choices,
			'month_choices': MONTH_CHOICES,
		},
	)


@login_required
def accounting_ledger(request):
	if request.method == 'POST':
		entry_form = LedgerEntryForm(request.POST)
		if entry_form.is_valid():
			entry = entry_form.save(commit=False)
			entry.created_by = request.user
			entry.save()
			if not entry.voucher_no:
				entry.voucher_no = f'LED-{entry.entry_date.strftime("%Y%m%d")}-{entry.id:05d}'
				entry.save(update_fields=['voucher_no', 'updated_at'])
			messages.success(request, 'Ledger entry added successfully.')
			return redirect('accounting_ledger')
	else:
		entry_form = LedgerEntryForm(initial={'entry_date': timezone.localdate()})

	ledger_data = _get_ledger_data(request)
	ordered_entries = ledger_data['entries']

	if request.GET.get('format') == 'csv':
		response = HttpResponse(content_type='text/csv')
		response['Content-Disposition'] = 'attachment; filename="ledger_export.csv"'
		writer = csv.writer(response)
		writer.writerow(['Date', 'Voucher', 'Reference', 'Particulars', 'Category', 'Type', 'Amount', 'Payment Method', 'Running Balance'])
		for item in ordered_entries:
			writer.writerow([
				item.entry_date,
				item.voucher_no,
				item.reference_id,
				item.particulars,
				item.category,
				item.entry_type,
				item.amount,
				item.payment_method,
				item.running_balance,
			])
		return response

	context = {'entry_form': entry_form, **ledger_data}
	return render(request, 'accounting/ledger.html', context)


@login_required
def accounting_ledger_report(request):
	ledger_data = _get_ledger_data(request)
	context = {
		**ledger_data,
		'generated_on': timezone.localdate(),
	}
	return render(request, 'accounting/ledger_report.html', context)


@login_required
def money_receipt(request, sponsorship_id):
	sponsorship = get_object_or_404(Sponsorship.objects.select_related('student', 'donor'), id=sponsorship_id)
	donation_type = request.GET.get('donation_type', '').strip() or 'Sponsor a Child'
	payment_method = request.GET.get('payment_method', '').strip().lower() or 'bank'
	valid_methods = {'cash', 'bank', 'mobile_banking', 'cheque'}
	if payment_method not in valid_methods:
		payment_method = 'bank'
	quantity = request.GET.get('quantity', '1').strip() or '1'
	amount_in_words = f"{_number_to_words(sponsorship.amount)} Taka Only"

	return render(
		request,
		'accounting/receipt.html',
		{
			'sponsorship': sponsorship,
			'issue_date': timezone.localdate(),
			'donation_month': sponsorship.sponsorship_date.strftime('%B %Y'),
			'donation_type': donation_type,
			'quantity': quantity,
			'amount_in_words': amount_in_words,
			'payment_method': payment_method,
			'mail_to': sponsorship.donor.email,
			'receipt_no': f'RCPT-{sponsorship.id:06d}',
		},
	)


@login_required
def send_money_receipt_email(request, sponsorship_id):
	if request.method != 'POST':
		messages.warning(request, 'Invalid request method for sending receipt email.')
		return money_receipt(request, sponsorship_id)

	sponsorship = get_object_or_404(Sponsorship.objects.select_related('student', 'donor'), id=sponsorship_id)
	recipient = request.POST.get('mail_to', '').strip() or sponsorship.donor.email
	if not recipient:
		messages.error(request, 'No recipient email found for this donor.')
		return money_receipt(request, sponsorship_id)

	donation_type = request.POST.get('donation_type', '').strip() or 'Sponsor a Child'
	payment_method = request.POST.get('payment_method', '').strip().lower() or 'bank'
	if payment_method not in {'cash', 'bank', 'mobile_banking', 'cheque'}:
		payment_method = 'bank'
	quantity = request.POST.get('quantity', '1').strip() or '1'
	receipt_no = f'RCPT-{sponsorship.id:06d}'
	issue_date = timezone.localdate()
	donation_month = sponsorship.sponsorship_date.strftime('%B %Y')
	amount_in_words = f"{_number_to_words(sponsorship.amount)} Taka Only"

	pdf_bytes = _build_receipt_pdf(
		sponsorship,
		receipt_no,
		issue_date,
		donation_month,
		donation_type,
		quantity,
		amount_in_words,
		payment_method,
	)

	email = EmailMessage(
		subject=f'Donation Receipt {receipt_no}',
		body='Please find attached your donation receipt PDF. Thank you for your support.',
		to=[recipient],
	)
	email.attach(f'{receipt_no}.pdf', pdf_bytes, 'application/pdf')
	email.send(fail_silently=False)

	messages.success(request, f'Receipt email sent to {recipient}.')
	return money_receipt(request, sponsorship_id)


@login_required
def acknowledgement_letter(request, sponsorship_id):
	sponsorship = get_object_or_404(Sponsorship.objects.select_related('student', 'donor'), id=sponsorship_id)
	donor_sponsorships = Sponsorship.objects.filter(donor=sponsorship.donor).order_by('sponsorship_date', 'id')

	donation_rows = []
	for item in donor_sponsorships:
		donation_rows.append(
			{
				'donation_date': item.sponsorship_date,
				'donation_year': f'{item.sponsorship_date.year}-{item.sponsorship_date.year + 1}',
				'amount': item.amount,
				'currency': item.currency,
				'donation_type': 'Sponsor a Child',
			}
		)

	total_amount = donor_sponsorships.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')

	return render(
		request,
		'accounting/acknowledgement.html',
		{
			'sponsorship': sponsorship,
			'donation_rows': donation_rows,
			'total_amount': total_amount,
			'issue_date': timezone.localdate(),
			'reference_no': f'ACK-{sponsorship.id:06d}',
			'mail_to': sponsorship.donor.email,
			'org_address_line': ORG_ADDRESS_LINE,
		},
	)


@login_required
def send_acknowledgement_email(request, sponsorship_id):
	if request.method != 'POST':
		messages.warning(request, 'Invalid request method for sending acknowledgement email.')
		return acknowledgement_letter(request, sponsorship_id)

	sponsorship = get_object_or_404(Sponsorship.objects.select_related('student', 'donor'), id=sponsorship_id)
	recipient = request.POST.get('mail_to', '').strip() or sponsorship.donor.email
	if not recipient:
		messages.error(request, 'No recipient email found for this donor.')
		return acknowledgement_letter(request, sponsorship_id)

	donor_sponsorships = Sponsorship.objects.filter(donor=sponsorship.donor).order_by('sponsorship_date', 'id')
	donation_rows = []
	for item in donor_sponsorships:
		donation_rows.append(
			{
				'donation_date': item.sponsorship_date,
				'donation_year': f'{item.sponsorship_date.year}-{item.sponsorship_date.year + 1}',
				'amount': item.amount,
				'currency': item.currency,
				'donation_type': 'Sponsor a Child',
			}
		)
	total_amount = donor_sponsorships.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	reference_no = f'ACK-{sponsorship.id:06d}'
	issue_date = timezone.localdate()

	pdf_bytes = _build_acknowledgement_pdf(sponsorship, reference_no, issue_date, donation_rows, total_amount)

	email = EmailMessage(
		subject=f'Acknowledgement Letter {reference_no}',
		body='Please find attached your acknowledgement letter PDF. Thank you for your contribution.',
		to=[recipient],
	)
	email.attach(f'{reference_no}.pdf', pdf_bytes, 'application/pdf')
	email.send(fail_silently=False)

	messages.success(request, f'Acknowledgement email sent to {recipient}.')
	return acknowledgement_letter(request, sponsorship_id)


@login_required
def donor_statement(request):
	filters = _parse_period_filters(request)
	queryset = Sponsorship.objects.select_related('student', 'donor').order_by('donor__name', '-sponsorship_date', '-id')
	queryset = _apply_accounting_filters(queryset, filters)

	donor = None
	if filters['donor_id']:
		donor = get_object_or_404(Donor, id=filters['donor_id'])

	total_amount = queryset.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
	summary_by_donor = queryset.values('donor__id', 'donor__name', 'donor__donor_type').annotate(
		total_entries=Count('id'),
		total_amount=Sum('amount'),
	).order_by('donor__name')

	statement_scope = 'All Donors'
	if donor:
		statement_scope = f'Single Donor: {donor.name}'
	elif filters['donor_type'] == Donor.TYPE_ORGANIZATION:
		statement_scope = 'Organization Donors'
	elif filters['donor_type'] == Donor.TYPE_INDIVIDUAL:
		statement_scope = 'Individual Donors'

	if request.GET.get('format') == 'csv':
		response = HttpResponse(content_type='text/csv')
		response['Content-Disposition'] = 'attachment; filename="donor_statement.csv"'
		writer = csv.writer(response)
		writer.writerow(['Date', 'Donor', 'Donor Type', 'Student', 'Amount', 'Currency', 'Status'])
		for row in queryset:
			writer.writerow([
				row.sponsorship_date,
				row.donor.name,
				row.donor.donor_type,
				row.student.name,
				row.amount,
				row.currency,
				'Active' if row.is_active else 'Ended',
			])
		return response

	return render(
		request,
		'accounting/statement.html',
		{
			'sponsorships': queryset,
			'summary_by_donor': summary_by_donor,
			'total_amount': total_amount,
			'filters': filters,
			'statement_scope': statement_scope,
			'selected_donor': donor,
			'generated_on': timezone.localdate(),
		},
	)
