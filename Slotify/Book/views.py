from django.shortcuts import render, redirect, get_object_or_404, HttpResponseRedirect
from .models import Resource, Reservation, PendingBookingRequest
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Q
from django.utils.dateparse import parse_datetime
from .forms import CustomLoginForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden
import colorsys, json
from .forms import RecurringBookingForm
from django.utils.dateparse import parse_datetime
import json
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from .models import Resource, Reservation, PendingBookingRequest
from .forms import RecurringBookingForm
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail



@login_required
def home_view(request):
    query = request.GET.get('q', '')
    if query:
        resources = Resource.objects.filter(
            Q(title__icontains=query)
        )
    else:
        resources = Resource.objects.all()

    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        print("Ajax")
        html = render_to_string("Book/resource_cards.html", {'Resources': resources})
        return JsonResponse({'html': html})

    return render(request,'Book/home.html', {'Resources' : resources})

def send_booking_request_email(pending_bookings, manager):
    subject = 'New Booking Request'
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = [manager.email]

    print(manager.email)  # good for debugging

    context = {
        'pending_bookings': pending_bookings,  # notice plural
        # No approve/deny URL at email level — move it inside each booking
    }

    html_content = render_to_string('email/booking_request.html', context)

    email = EmailMultiAlternatives(subject, '', from_email, to_email)
    email.attach_alternative(html_content, "text/html")
    email.send()

@login_required
def book_resource(request, resource_id):
    resource = get_object_or_404(Resource, pk=resource_id)
    print(request.body)
    
    if request.method == "POST":
        print("tjhsdf")
        try:
            data = json.loads(request.body)
            bookings = data.get("bookings", [])
            description = data.get('description', '')
            participant = data.get('participants', [])
            print(participant)
            
        except (json.JSONDecodeError, KeyError):
            return JsonResponse({"error": "Invalid data."}, status=400)

        if not bookings:
            return JsonResponse({"error": "No booking slots provided."}, status=400)

        user_profile = request.user.userprofile
        username = request.user.username

        participant_emails = list(User.objects.filter(username__in=participant).values_list('email', flat=True))
        participants = User.objects.filter(username__in=participant)

        if user_profile.job_title.lower() in ["intern", "junior employee"]:
            print("fsdfs")
            # Junior/Intern flow (send pending requests)
            if not user_profile.manager:
                return JsonResponse({"error": "You don't have a manager assigned. Cannot process booking."}, status=400)
            pending_bookings = []
            manager = request.user.userprofile.manager 
            for booking in bookings:
                start_time = parse_datetime(booking.get("start_time"))
                end_time = parse_datetime(booking.get("end_time"))

                if not start_time or not end_time:
                    return JsonResponse({"error": "Missing or invalid dates."}, status=400)

                # Optionally, you could check for conflict even for pending requests here if needed
                pending_request = PendingBookingRequest.objects.create(
                    requester=request.user,
                    manager=user_profile.manager,
                    start_time=start_time,
                    end_time=end_time,
                    resource=resource,
                    description=description,
                )
                pending_bookings.append(pending_request)
                
                pending_request.participants.set(participants)

            send_booking_request_email(pending_bookings, manager)
            return JsonResponse({
                "pending": True,
                "message": "Your booking request(s) have been sent to your manager for approval."
            }, status=200)

        else:
            # Senior employee flow (direct booking)
            conflicting_slots = []
            valid_slots = []

            for booking in bookings:
                start_time = parse_datetime(booking.get("start_time"))
                end_time = parse_datetime(booking.get("end_time"))

                if not start_time or not end_time:
                    return JsonResponse({"error": "Missing or invalid dates."}, status=400)

                conflicts = Reservation.objects.filter(
                    resource=resource,
                    start_time__lt=end_time,
                    end_time__gt=start_time
                )

                if conflicts.exists():
                    conflicting_slots.append({
                        "start_time": start_time.isoformat(),
                        "end_time": end_time.isoformat()
                    })
                else:
                    valid_slots.append((start_time, end_time))

            if conflicting_slots:
                return JsonResponse({
                    "conflicts": conflicting_slots,
                    "message": "Some slots are already booked. Please choose different times."
                }, status=409)
            

            for start_time, end_time in valid_slots:
                reservation = Reservation.objects.create(
                    user=request.user,
                    resource=resource,
                    start_time=start_time,
                    end_time=end_time,
                    description=description
                )
                reservation.participants.set(participants)

            send_meeting_invitations(username, resource,participant_emails, description, start_time, end_time)
            return JsonResponse({
                "success": True,
                "message": "Booking successful."
            }, status=200)

    # GET request - show booking page
    return render(request, 'Book/book_resource.html', {
        'resource': resource,
        'form': RecurringBookingForm()
    })


def generate_distinct_colours(n):
    colours = []
    for i in range(n):
        hue = i / n
        lightness = 0.6
        saturation = 0.7
        rgb = colorsys.hls_to_rgb(hue, lightness, saturation)
        hex_colour = '#%02x%02x%02x' % tuple(int(c * 255) for c in rgb)
        colours.append(hex_colour)
    return colours

@login_required
def get_reservations(request, resource_id):
    reservations = Reservation.objects.filter(resource_id=resource_id)
    usernames = sorted(set(r.user.username for r in reservations))
    colours = generate_distinct_colours(len(usernames))
    colour_map = dict(zip(usernames, colours))

    events = []
    for r in reservations:
        events.append({
            "id": r.id,
            "title": f"{r.user.username} - Booked",
            "start": r.start_time.isoformat(),
            "end": r.end_time.isoformat(),
            "backgroundColor": colour_map[r.user.username],
            "borderColor": colour_map[r.user.username],
            "display": "block",
            "can_cancel": r.user == request.user,
        })

    return JsonResponse(events, safe=False)


def login_view(request):
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()  
            login(request, user)    
            next_url = request.GET.get('next') or reverse('home')
            return HttpResponseRedirect(next_url)
    else:
        form = CustomLoginForm()

    return render(request, 'Book/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')



@require_POST
@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Reservation, id=booking_id)
    if booking.user != request.user:
        return HttpResponseForbidden("You are not allowed to cancel this booking.")
    booking.delete()
    return JsonResponse({"status": "success"})



def generate_distinct_colours(n):
    """Generate n visually distinct colours."""
    colours = []
    for i in range(n):
        hue = i / n
        lightness = 0.6
        saturation = 0.7
        rgb = colorsys.hls_to_rgb(hue, lightness, saturation)
        hex_colour = '#%02x%02x%02x' % tuple(int(c * 255) for c in rgb)
        colours.append(hex_colour)
    return colours

@login_required
def all_bookings(request):
    reservations = Reservation.objects.select_related('resource', 'user')
    resource_names = sorted(set(res.resource.title for res in reservations))
    colours = generate_distinct_colours(len(resource_names))
    colour_map = dict(zip(resource_names, colours))

    events = []
    for res in reservations:
        events.append({
            "id": res.id,
            "title": f"{res.resource.title} - {res.user.username}",
            "start": res.start_time.isoformat(),
            "end": res.end_time.isoformat(),
            "backgroundColor": colour_map[res.resource.title],
            "borderColor": colour_map[res.resource.title],
            "extendedProps": {
                "can_cancel": res.user == request.user,
                "resource": res.resource.title,
            }
        })

    return JsonResponse(events, safe=False)

@login_required
def user_bookings(request):
    bookings = Reservation.objects.filter(user=request.user)
    resources = sorted(set(booking.resource.title for booking in bookings))
    colours = generate_distinct_colours(len(resources))
    colour_map = dict(zip(resources, colours))

    events = []
    for booking in bookings:
        events.append({
            "id": booking.id,
            "title": f"{booking.resource.title}",
            "start": booking.start_time.isoformat(),
            "end": booking.end_time.isoformat(),
            "backgroundColor": colour_map[booking.resource.title],
            "borderColor": colour_map[booking.resource.title],
            "extendedProps": {
                "resource_id": booking.resource.id,
                "can_cancel": True,
            }
        })
    return JsonResponse(events, safe=False)


@login_required
def approve_booking(request, booking_id):
    # Fetch the pending booking request
    pending_booking = get_object_or_404(PendingBookingRequest, id=booking_id)
    
    # Ensure the logged-in user is the assigned manager for this booking request
    token = request.GET.get("token")
    try:
        pending_booking = PendingBookingRequest.objects.get(approval_token=token)
    except PendingBookingRequest.DoesNotExist:
        return JsonResponse("Invalid or expired approval link.", status=400)

    # Parse the requested start and end time of the booking
    start_time = pending_booking.start_time
    end_time = pending_booking.end_time
    
    # Check if the resource is already booked in the requested time slot
    conflicting_reservations = Reservation.objects.filter(
        resource=pending_booking.resource,
        start_time__lt=end_time,
        end_time__gt=start_time
    )

    if conflicting_reservations.exists():
        return JsonResponse({
            "error": "The requested time slot is already booked by someone else. Booking cannot be approved."
        }, status=409)

    # If no conflicts, approve the booking
    reservation = Reservation.objects.create(
        user=pending_booking.requester,
        resource=pending_booking.resource,
        start_time=start_time,
        end_time=end_time,
        description=pending_booking.description  # also fixed typo: "desciption" → "description"
    )

    participants = pending_booking.participants.all()
    reservation.participants.set(participants)

    # Assuming `participants` is a queryset of User objects
 # This is how you fetch participants

# Convert the participants queryset into a list of emails
    participant_emails = participants.values_list('email', flat=True)

    # Optionally, update the status of the pending booking request
    user = User.objects.get(id=pending_booking.requester_id).username
    resource = get_object_or_404(Resource, pk=pending_booking.resource_id)
    send_meeting_invitations(user, resource,participant_emails,pending_booking.description, start_time, end_time)
    pending_booking.delete()

    # Send a confirmation email (you can modify or remove this as needed)
    # send_confirmation_email(pending_booking)

    

    return JsonResponse({"success": "Booking approved successfully."})


@login_required
def deny_booking(request, booking_id):
    # Fetch the pending booking request
    pending_booking = get_object_or_404(PendingBookingRequest, id=booking_id)
    
    # Ensure the logged-in user is the assigned manager for this booking request
    token = request.GET.get("token")
    try:
        pending_booking = PendingBookingRequest.objects.get(approval_token=token)
    except PendingBookingRequest.DoesNotExist:
        return JsonResponse("Invalid or expired approval link.", status=400)

    # Update the status of the pending booking request to 'denied'
    pending_booking.status = 'denied'
    pending_booking.delete()


    return JsonResponse({"success": "Booking request denied."})

@login_required
def user_search(request):
    query = request.GET.get('q', '')
    users = User.objects.filter(username__icontains=query).exclude(pk=request.user.pk)
    usernames = list(users.values_list('username', flat=True)[:10])
    return JsonResponse(usernames, safe=False)



def send_meeting_invitations(username, resource,  participant_emails, meeting_description, start_time, end_time):
    subject = f"Invitation by : {username}"
    message = f"""
You are invited to a meeting.

AT : {resource.title}

Start Time: {start_time.strftime('%A, %d %B %Y at %I:%M %p')}
End Time: {end_time.strftime('%A, %d %B %Y at %I:%M %p')}

Description:
{meeting_description}

Please mark your calendar.

Regards,
Meeting Scheduler
"""
    print(participant_emails)

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=participant_emails,
        fail_silently=False,
    )

    print("sent")

@login_required
def profile_view(request):
    # Uses the related_name='invitations' on Reservation.participants
    invited_meetings = request.user.invitations.all().order_by('start_time')
    return render(request, 'Book/profile.html', {
        'invited_meetings': invited_meetings
    })



