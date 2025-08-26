let calendar;
let isSubmitting = false;


function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }

    return cookieValue;
}


document.addEventListener('DOMContentLoaded', function () {
    var calendarEl = document.getElementById('calendar');

    calendar = new FullCalendar.Calendar(calendarEl, {
        initialView: 'timeGridWeek',
        selectable: true,
        nowIndicator: true,
        headerToolbar: {
          left: 'prev,next today',
          center: 'title',
          right: 'timeGridWeek,timeGridDay'
        },
        // 👇 Set min/max time
        slotMinTime: "08:00:00",
        slotMaxTime: "19:00:00",
      
        // 👇 Disable past date/time selection
        validRange: function(nowDate) {
            let endDate = new Date(nowDate);
            endDate.setDate(endDate.getDate() + 28); // Add 28 days
        
            return {
                start: nowDate,      // Today
                end: endDate         // 28 days from today
            };
        },

        eventSources: [{
            url:GET_BBOKINGS_URL,
            method: 'GET',
            failure: function() {
                alert('There was an error fetching bookings!');
            }
        }],

        eventClick: function(info) {
          const eventObj = info.event;      
          const now = new Date();
      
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
                  alert("Only future bookings can be cancelled.");
              }
          } else {
              alert("You can only cancel your own bookings.");
          }
      },
      
        // 👇 When a user selects a time range
        select: function(info) {
          const now = new Date();
      
          // Check if selected start time is in the past
          if (info.start < now) {
            alert("You can't book past time slots!");
            return;
          }
      
          document.getElementById("start_time").value = info.startStr;
          document.getElementById("end_time").value = info.endStr;
        }
      });

    calendar.render();
});

let bookingsToSubmit = []; // Global temporary storage

// ========== Open / Close for Recurring Modal ==========
document.addEventListener("DOMContentLoaded", function () {
    const modal = document.getElementById("recurring-modal");
    const openBtn = document.getElementById("open-recurring-modal");
    const closeBtn = document.querySelector(".close-btn");

    openBtn.onclick = () => modal.style.display = "block";
    closeBtn.onclick = () => modal.style.display = "none";
    window.onclick = (e) => {
      if (e.target === modal) modal.style.display = "none";
    };
});

function prepareBookingsAndOpenModal(bookings) {
  bookingsToSubmit = bookings;  // Save the bookings globally
  document.getElementById("meeting-modal").style.display = "block";
}


// ========== Recurring Booking Submit (FIRST STEP) ==========
let submit_recurring = document.getElementById('submit-recurring');
submit_recurring.addEventListener('click', () => {
    const startRaw = document.getElementById("id_start_time").value;
    const endRaw = document.getElementById("id_end_time").value;

    const selectedWeeks = Array.from(document.querySelectorAll('input[name="weeks"]:checked')).map(el => parseInt(el.value));
    const selectedDays = Array.from(document.querySelectorAll('input[name="days"]:checked')).map(el => parseInt(el.value));

    if (!startRaw || !endRaw || selectedWeeks.length === 0 || selectedDays.length === 0) {
        alert("Please select a time range, at least one week and one day.");
        return;
    }

    function timeStringToDate(baseDate, timeStr) {
        const [hours, minutes] = timeStr.split(":").map(Number);
        const date = new Date(baseDate);
        date.setHours(hours, minutes, 0, 0);
        return date;
    }

    const bookings = [];
    const today = new Date();
    today.setHours(0, 0, 0, 0); 

    selectedWeeks.forEach(weekNum => {
        selectedDays.forEach(dayNum => {
            if (dayNum === 7) return; 

            const base = new Date(today);
            const dayOffset = base.getDay() === 0 ? -6 : 1 - base.getDay(); 
            base.setDate(base.getDate() + dayOffset + 7 * (weekNum - 1) + (dayNum - 1));

            const maxDate = new Date(today);
            maxDate.setDate(maxDate.getDate() + 27);  // 27 to include today = 28 days total
            if (base > maxDate) return;

            if (weekNum === 1 && base < today) return; 

            const start = timeStringToDate(base, startRaw);
            const end = timeStringToDate(base, endRaw);

            const startHour = start.getHours() + start.getMinutes() / 60;
            const endHour = end.getHours() + end.getMinutes() / 60;

            if (startHour >= 8 && endHour <= 18 && start < end) {
                bookings.push({
                    start_time: start.toISOString(),
                    end_time: end.toISOString()
                });
            }
        });
    });

    if (bookings.length === 0) {
        alert("No valid bookings generated. Make sure the time is between 08:00 and 18:00.");
        return;
    }

    // ========== Instead of submitting, first store and open Meeting Modal ==========
    prepareBookingsAndOpenModal(bookings);
});

// ========== Single Booking Submit ==========
document.getElementById("single-booking-form").addEventListener("submit", function (e) {
    e.preventDefault();

    const resourceId = RESOURCE_ID;
    const start = document.getElementById("start_time").value;
    const end = document.getElementById("end_time").value;

    if (!start || !end) {
        alert("Please select a time range.");
        return;
    }

    const bookings = [{
        start_time: new Date(start).toISOString(),
        end_time: new Date(end).toISOString()
    }];

    console.log(bookingsToSubmit)
    prepareBookingsAndOpenModal(bookings);
});



let selectedUsers = [];

document.getElementById("user-search").addEventListener("input", function () {
    console.log("queryinggggg")
    const query = this.value.trim();
    if (query.length < 2) {
        document.getElementById("suggestions").innerHTML = "";
        return;
    }

    fetch(`/user_search/?q=${query}`, )
        .then(res => res.json())
        .then(users => {
            const suggestions = users
                .filter(user => !selectedUsers.includes(user))
                .map(user => `<div class="suggestion" data-user="${user}">${user}</div>`)
                .join("");
            document.getElementById("suggestions").innerHTML = suggestions;
        });
});

document.getElementById("suggestions").addEventListener("click", function (e) {
    if (e.target.classList.contains("suggestion")) {
        const user = e.target.getAttribute("data-user");
        if (!selectedUsers.includes(user)) {
            selectedUsers.push(user);
            updateSelectedUsers();
        }
        document.getElementById("user-search").value = "";
        document.getElementById("suggestions").innerHTML = "";
    }
});

function updateSelectedUsers() {
    const container = document.getElementById("selected-users");
    container.innerHTML = selectedUsers.map(user =>
        `<span class="tag">${user} <button onclick="removeUser('${user}')">x</button></span>`
    ).join(" ");
    document.getElementById("participant-emails").value = selectedUsers.join(",");
}

function removeUser(user) {
    selectedUsers = selectedUsers.filter(u => u !== user);
    updateSelectedUsers();
}



// Then later when clicking confirm button:
document.getElementById("submit-meeting-details").addEventListener("click", () => {
    if (isSubmitting) return;  // block multiple submissions
    isSubmitting = true;

    const description = document.getElementById("meeting-description").value.trim();

    if (!description) {
        alert("Please enter a meeting description.");
        isSubmitting = false;
        return;
    }

    // Show loading spinner
    document.getElementById("loading-overlay").style.display = "flex";

    fetch(RESOURCE_BOOKINGS_URL, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
        },
        body: JSON.stringify({
            bookings: bookingsToSubmit,
            description: description, 
            participants : selectedUsers,
            resource : RESOURCE_ID
        }),
    })
    .then(async response => {
        const data = await response.json().catch(() => null);
        document.getElementById("loading-overlay").style.display = "none";
        if (!data) throw new Error("Invalid JSON returned");

        if (data.pending) {
            alert("Your booking requests have been sent to your manager for approval.");
        } else if (data.success) {
            calendar.refetchEvents();
        } else if (data.conflicts) {
            const conflictTimes = data.conflicts.map(slot => 
                `- ${new Date(slot.start_time).toLocaleString()} to ${new Date(slot.end_time).toLocaleString()}`
            ).join('\n');
            alert("The following slots are already booked:\n\n" + conflictTimes);
        } else {
            alert(data.error || "Booking failed.");
        }

    })
    .catch(error => {
        console.error("Error:", error);
        alert("An unexpected error occurred.");
    })
    .finally(() => {
        document.getElementById("meeting-modal").style.display = "none";
        isSubmitting = false;
    });
});

document.addEventListener("DOMContentLoaded", function () {
  const meetingModal = document.getElementById("meeting-modal");
  const meetingCloseBtn = document.querySelector(".meeting-close-btn");

  meetingCloseBtn.onclick = () => meetingModal.style.display = "none";

  window.onclick = (e) => {
      if (e.target === meetingModal) {
          meetingModal.style.display = "none";
      }
  };
});





