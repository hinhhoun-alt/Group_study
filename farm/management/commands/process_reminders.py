from django.core.management.base import BaseCommand
from django.utils import timezone

from farm.models import FarmingSchedule, Notification


class Command(BaseCommand):
    help = "Mark overdue schedules and create in-app reminder notifications."

    def handle(self, *args, **options):
        now = timezone.now()
        schedules = FarmingSchedule.objects.filter(
            status=FarmingSchedule.Status.PENDING,
            due_datetime__lte=now,
        )
        created = 0

        for schedule in schedules:
            schedule.status = FarmingSchedule.Status.OVERDUE
            schedule.save(update_fields=["status"])
            exists = Notification.objects.filter(
                owner=schedule.owner,
                notification_type=Notification.Type.SCHEDULE,
                message=schedule.title,
                is_read=False,
            ).exists()
            if not exists:
                Notification.objects.create(
                    owner=schedule.owner,
                    notification_type=Notification.Type.SCHEDULE,
                    message=f"Overdue: {schedule.title}",
                    link="/farm/schedules/",
                )
                created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed overdue schedules; created {created} notification(s)."
            )
        )
