from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone


User = get_user_model()


class LedgerEntry(models.Model):
	TYPE_DEBIT = 'debit'
	TYPE_CREDIT = 'credit'
	ENTRY_TYPE_CHOICES = [
		(TYPE_DEBIT, 'Debit'),
		(TYPE_CREDIT, 'Credit'),
	]

	CATEGORY_DONATION = 'donation'
	CATEGORY_EXPENSE = 'expense'
	CATEGORY_SALARY = 'salary'
	CATEGORY_UTILITIES = 'utilities'
	CATEGORY_BANK = 'bank'
	CATEGORY_ADJUSTMENT = 'adjustment'
	CATEGORY_OTHER = 'other'
	CATEGORY_CHOICES = [
		(CATEGORY_DONATION, 'Donation'),
		(CATEGORY_EXPENSE, 'Expense'),
		(CATEGORY_SALARY, 'Salary'),
		(CATEGORY_UTILITIES, 'Utilities'),
		(CATEGORY_BANK, 'Bank'),
		(CATEGORY_ADJUSTMENT, 'Adjustment'),
		(CATEGORY_OTHER, 'Other'),
	]

	METHOD_CASH = 'cash'
	METHOD_BANK = 'bank'
	METHOD_MOBILE_BANKING = 'mobile_banking'
	METHOD_CHEQUE = 'cheque'
	METHOD_OTHER = 'other'
	PAYMENT_METHOD_CHOICES = [
		(METHOD_CASH, 'Cash'),
		(METHOD_BANK, 'Bank'),
		(METHOD_MOBILE_BANKING, 'Mobile Banking'),
		(METHOD_CHEQUE, 'Cheque'),
		(METHOD_OTHER, 'Other'),
	]

	entry_date = models.DateField(default=timezone.localdate)
	voucher_no = models.CharField(max_length=40, blank=True)
	reference_id = models.CharField(max_length=60, blank=True)
	particulars = models.CharField(max_length=255)
	category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
	entry_type = models.CharField(max_length=10, choices=ENTRY_TYPE_CHOICES)
	amount = models.DecimalField(max_digits=12, decimal_places=2)
	payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=METHOD_BANK)
	notes = models.TextField(blank=True)
	created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='ledger_entries')
	sponsorship = models.OneToOneField('sponsorships.Sponsorship', null=True, blank=True, on_delete=models.SET_NULL, related_name='ledger_entry')
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['entry_date', 'id']

	def __str__(self):
		return f"{self.entry_date} {self.particulars} ({self.entry_type})"

	@property
	def signed_amount(self):
		if self.entry_type == self.TYPE_CREDIT:
			return self.amount
		return -self.amount

