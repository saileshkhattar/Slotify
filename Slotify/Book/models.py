from django.db import models
from django.contrib.auth.models import User
from django import forms
from django.core.exceptions import ValidationError
import uuid

class Resource(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    image = models.ImageField(upload_to='resource_images/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
    
class Reservation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True, null=True)
    participants = models.ManyToManyField(User, related_name='invitations') 

    def __str__(self):
        return f"{self.user} reserved {self.resource} from {self.start_time} to {self.end_time}"
    


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    JOB_TITLES = [
        ("Intern", "Intern"),
        ("Junior Employee", "Junior Employee"),
        ("Senior Employee", "Senior Employee"),
        ("Manager", "Manager"),
        ("Department Head", "Department Head"),
        ("Branch Manager", "Branch Manager"),
    ]
    job_title = models.CharField(max_length=100, choices=JOB_TITLES, blank =True, null=True)
    phone_number = models.CharField(max_length=20, blank=True,null=True)
    address = models.TextField(blank=True,null=True)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='subordinates')

    def __str__(self):
        return self.user.username
    
    def clean(self):
        """
        Ensure that a user cannot be assigned a manager who is at a lower level.
        """
        if self.manager:
            # Hierarchy of job titles, higher level is considered a higher number
            job_hierarchy = {
                "Intern": 1,
                "Junior Employee": 2,
                "Senior Employee": 3,
                "Manager": 4,
                "Department Head": 5,
                "Branch Manager": 6,
            }

            # Compare job titles
            manager_profile = self.manager.userprofile
            if job_hierarchy.get(self.job_title) > job_hierarchy.get(manager_profile.job_title):
                raise ValidationError(f"{self.manager.username} is not a valid manager for a {self.job_title}.")
        
        # Continue with other validations if needed
        super().clean()
    
class PendingBookingRequest(models.Model):
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pending_requests')
    manager = models.ForeignKey(User, on_delete=models.CASCADE, related_name='approvals')
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=(
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('denied', 'Denied'),
    ), default='pending')
    description = models.TextField(blank=True, null=True)
    approval_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    participants = models.ManyToManyField(User, related_name='pending_invitations') 

    def __str__(self):
        return f"{self.requester} -> {self.manager} for {self.resource.title} ({self.status})"




