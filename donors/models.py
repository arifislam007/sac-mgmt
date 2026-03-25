from django.db import models


class Donor(models.Model):
	TYPE_INDIVIDUAL = 'individual'
	TYPE_ORGANIZATION = 'organization'
	DONOR_TYPE_CHOICES = [
		(TYPE_INDIVIDUAL, 'Individual'),
		(TYPE_ORGANIZATION, 'Organization'),
	]

	name = models.CharField(max_length=100)
	email = models.EmailField(unique=True)
	phone = models.CharField(max_length=20)
	address = models.TextField(blank=True)
	country = models.CharField(max_length=50, blank=True)
	donor_type = models.CharField(max_length=20, choices=DONOR_TYPE_CHOICES, default=TYPE_INDIVIDUAL)
	notes = models.TextField(blank=True)
	is_active = models.BooleanField(default=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['name']

	def __str__(self):
		return f"{self.name} ({self.email})"
