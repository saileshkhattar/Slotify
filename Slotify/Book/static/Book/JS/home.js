const input = document.getElementById("search-input");

input.addEventListener("input", function () {
  const query = input.value;
  fetch(`/?q=${query}`, {
    headers: {
      "X-Requested-With": "XMLHttpRequest"
    }
  })
  .then(response => response.json())
  .then(data => {
    document.getElementById("resource-cards").innerHTML = data.html;
    const cards = document.querySelectorAll('.card');
    
    if (cards.length === 1) {
    const singleCard = cards[0];
    singleCard.style.flex = '0 1 100%';
    singleCard.style.maxWidth = '600px';
    singleCard.style.margin = '0 auto';
    }
  });
});



document.addEventListener('DOMContentLoaded', function() {
    const allCalendarEl = document.getElementById('all-bookings-calendar');

    const now = new Date();

    // User Calendar: Displays bookings made by the logged-in use

    // All Bookings Calendar: Displays all bookings for all resources
    const allCalendar = new FullCalendar.Calendar(allCalendarEl, {
        initialView: 'timeGridWeek',
        eventSources: [{
            url: ALL_BOOKINGS_URL,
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
            
            if (eventObj.start >= now) {
                // Show details or read-only view (no cancellation option for all bookings)
                alert(`Details for event: ${eventObj.title}`);
            } else {
                alert("You cannot modify past bookings.");
            }
        }
    });

    // Render both calendars
    allCalendar.render();
});

// Helper function to get CSRF token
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









