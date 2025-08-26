from django.core.management.base import BaseCommand
from Book.models import Reservation
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = 'Delete reservations that ended more than 1 month ago.'

    def handle(self, *args, **kwargs):
        one_month_ago = timezone.now() - timedelta(days=30)
        old_reservations = Reservation.objects.filter(end_time__lt=one_month_ago)
        count = old_reservations.count()
        old_reservations.delete()
        self.stdout.write(self.style.SUCCESS(f'Successfully deleted {count} old reservations.'))