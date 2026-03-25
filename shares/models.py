from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from secrets import token_urlsafe

from students.models import Student

User = get_user_model()


def generate_token():
	return token_urlsafe(32)


class Interest(models.Model):
	STATUS_PENDING = 'pending'
	STATUS_CONTACTED = 'contacted'
	STATUS_CONVERTED = 'converted'
	STATUS_LOST = 'lost'
	STATUS_CHOICES = [
		(STATUS_PENDING, 'Pending'),
		(STATUS_CONTACTED, 'Contacted'),
		(STATUS_CONVERTED, 'Converted'),
		(STATUS_LOST, 'Lost'),
	]

	student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='interests')
	donor_name = models.CharField(max_length=100)
	donor_email = models.EmailField()
	donor_phone = models.CharField(max_length=20)
	message = models.TextField(blank=True)
	interest_date = models.DateTimeField(auto_now_add=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
	follow_up_notes = models.TextField(blank=True)

	class Meta:
		ordering = ['-interest_date']

	def __str__(self):
		return f"{self.donor_name} -> {self.student.name}"


class ShareableLink(models.Model):
	student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='share_links')
	unique_token = models.CharField(max_length=64, unique=True, default=generate_token)
	created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	expires_at = models.DateTimeField(blank=True, null=True)
	is_active = models.BooleanField(default=True)
	click_count = models.PositiveIntegerField(default=0)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f"{self.student.name} link"

	@property
	def is_expired(self):
		return bool(self.expires_at and timezone.now() > self.expires_at)
