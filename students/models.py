from django.db import models


class Student(models.Model):
	STATUS_UNSPONSORED = 'unsponsored'
	STATUS_SPONSORED = 'sponsored'
	STATUS_CHOICES = [
		(STATUS_UNSPONSORED, 'Unsponsored'),
		(STATUS_SPONSORED, 'Sponsored'),
	]

	name = models.CharField(max_length=100)
	age = models.PositiveIntegerField()
	date_of_birth = models.DateField(blank=True, null=True)
	class_name = models.CharField(max_length=50)
	school = models.CharField(max_length=120, blank=True)
	short_story = models.TextField()
	picture = models.ImageField(upload_to='students/', blank=True, null=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_UNSPONSORED)
	is_active = models.BooleanField(default=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['name']

	def __str__(self):
		return self.name
