from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User

# Custom login form extending the AuthenticationForm
class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(max_length=150, label='Username')
    password = forms.CharField(widget=forms.PasswordInput, label='Password')


class RecurringBookingForm(forms.Form):
    start_time = forms.TimeField(
        widget=forms.TimeInput(
            attrs={'type': 'time', 'min': '08:00', 'max': '18:00'},
            format='%H:%M'
        )
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(
            attrs={'type': 'time', 'min': '08:00', 'max': '18:00'},
            format='%H:%M'
        )
    )
    
    WEEK_CHOICES = [
        ('1', 'Week 1'),
        ('2', 'Week 2'),
        ('3', 'Week 3'),
        ('4', 'Week 4'),
    ]
    weeks = forms.MultipleChoiceField(
        choices=WEEK_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    DAY_CHOICES = [
        ('1', 'Monday'),
        ('2', 'Tuesday'),
        ('3', 'Wednesday'),
        ('4', 'Thursday'),
        ('5', 'Friday'),
        ('6', 'Saturday'),
    ]
    days = forms.MultipleChoiceField(
        choices=DAY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False
    )