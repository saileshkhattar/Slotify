let userCalendarEl


function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener('DOMContentLoaded', function() {
    userCalendarEl = document.getElementById('user-calendar');
    const now = new Date();

    // User Calendar: Displays bookings made by the logged-in user
    const userCalendar = new FullCalendar.Calendar(userCalendarEl, {
        initialView: 'timeGridWeek',
        eventSources: [{
            url: USER_BOOKINGS_URL,
            method: 'GET',
            failure: function() {
                alert('There was an error fetching bookings!');
            }
        }],
        validRange: {
            start: now, // Only allow future bookings
        },
        slotMinTime: "08:00:00",
        slotMaxTime: "19:00:00",
        eventClick: function(info) {
            const eventObj = info.event;
            
            if (eventObj.extendedProps.can_cancel) {
                if (eventObj.start > now) {
                    if (confirm("Do you want to cancel this booking?")) {
                        fetch(`/cancel-booking/${eventObj.id}/`, {
                            method: 'POST',
                            headers: {
                                'X-CSRFToken': getCookie('csrftoken'),
                            },
                        })
                        .then(response => {
                            if (response.ok) {
                                eventObj.remove();  // Remove from calendar
                                alert("Booking cancelled successfully.");
                            } else {
                                alert("You are not allowed to cancel this booking.");
                            }
                        });
                    }
                } else {
                    alert("You can only cancel future bookings.");
                }
            } else {
                alert("You can only cancel your own bookings.");
            }
        },
        select: function(info) {
            // Check if selected start time is in the past
            if (info.start < now) {
                alert("You can't book past time slots!");
                return;
            }
            // Check if the selected range is within the valid range (08:00-19:00)
            if (info.start.getHours() < 8 || info.end.getHours() > 19) {
                alert("Please choose a time between 08:00 AM and 07:00 PM.");
                return;
            }

            document.getElementById("start_time").value = info.startStr;
            document.getElementById("end_time").value = info.endStr;
        }
    });
    userCalendar.render();
});