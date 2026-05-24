from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from transcriptions.models import Task
from transcriptions.notifications import send_task_due_soon_email


class Command(BaseCommand):
    help = (
        'Email assignees whose open tasks are due within the next N days '
        '(default: 1). Intended to be run from cron / a scheduler once per day.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--within-days',
            type=int,
            default=1,
            help='Send reminders for tasks due in the next N days (default 1).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='List what would be sent without sending.',
        )

    def handle(self, *args, **options):
        within_days = max(0, int(options['within_days']))
        dry_run = bool(options['dry_run'])
        today = timezone.localdate()
        cutoff = today + timedelta(days=within_days)

        qs = (
            Task.objects.filter(
                is_completed=False,
                due_date__isnull=False,
                due_date__gte=today,
                due_date__lte=cutoff,
                assigned_to__isnull=False,
            )
            .exclude(assigned_to__email='')
            .select_related('assigned_to', 'assigned_from', 'transcription')
        )

        sent = 0
        for task in qs:
            days_until_due = (task.due_date - today).days
            label = f'task {task.id} ("{task.title}") -> {task.assigned_to.email} (due in {days_until_due}d)'
            if dry_run:
                self.stdout.write(f'[dry-run] would send: {label}')
                continue
            send_task_due_soon_email(task, days_until_due)
            self.stdout.write(f'sent: {label}')
            sent += 1

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f'Dry-run complete. {qs.count()} candidate task(s).'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Sent {sent} reminder email(s).'))
