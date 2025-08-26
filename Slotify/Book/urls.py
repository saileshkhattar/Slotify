from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path('<int:resource_id>/', views.book_resource, name='book_resource'),
    path('reservations/<int:resource_id>/', views.get_reservations, name='get_reservations'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('cancel-booking/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    path('user-bookings/', views.user_bookings, name='user-bookings'),
    path('all-bookings/', views.all_bookings, name='all-bookings'),
    path('approve_booking/<int:booking_id>/', views.approve_booking, name='approve_booking'),
    path('deny_booking/<int:booking_id>/', views.deny_booking, name='deny_booking'),
    path('user_search/', views.user_search, name='user_search'),
    path('profile/', views.profile_view, name='profile'),
]
