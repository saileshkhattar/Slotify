from django.contrib import admin
from django.contrib.auth.models import User
from .models import Resource, Reservation, UserProfile, PendingBookingRequest
from django import forms

# If you had this before:
# admin.site.unregister(User)
# admin.site.register(User, CustomUserAdmin)

# Just register the profile separately

class UserProfileAdminForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = '__all__'

    def clean(self):
        """
        Custom clean method to validate manager assignment.
        """
        cleaned_data = super().clean()
        profile = self.instance

        profile.clean()  # This will invoke the custom clean method from the model.
        return cleaned_data

class UserProfileAdmin(admin.ModelAdmin):
    form = UserProfileAdminForm

admin.site.register(UserProfile, UserProfileAdmin)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at')
    search_fields = ('title',)

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('user', 'resource', 'start_time', 'end_time')
    list_filter = ('start_time', 'resource')

@admin.register(PendingBookingRequest)
class PendingBookingRequestAdmin(admin.ModelAdmin):
    list_display = ('requester', 'manager', 'resource', 'status', 'requested_at')
    list_filter = ('status',)
