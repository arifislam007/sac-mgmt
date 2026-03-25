from django.db import models
from django.utils import timezone

from donors.models import Donor
from students.models import Student


class Sponsorship(models.Model):
	student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='sponsorships')
	donor = models.ForeignKey(Donor, on_delete=models.CASCADE, related_name='sponsorships')
	amount = models.DecimalField(max_digits=10, decimal_places=2, default=1500)
	currency = models.CharField(max_length=10, default='BDT')
	sponsorship_date = models.DateField(default=timezone.now)
	end_date = models.DateField(blank=True, null=True)
	is_active = models.BooleanField(default=True)
	is_recurring = models.BooleanField(default=False)
	notes = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f"{self.student.name} sponsored by {self.donor.name}"
