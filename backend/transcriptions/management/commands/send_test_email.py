from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Send one test email to the given address to verify SMTP settings.'

    def add_arguments(self, parser):
        parser.add_argument('address', help='Recipient email address.')

    def handle(self, *args, **options):
        address = options['address'].strip()
        if not address or '@' not in address:
            raise CommandError('Provide a valid email address.')

        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            self.stdout.write(self.style.WARNING(
                'EMAIL_HOST_USER or EMAIL_HOST_PASSWORD is empty. SMTP auth will fail.'
            ))

        subject = 'Voice-to-Task: SMTP test email'
        body = (
            'This is a test email from the Voice-to-Task Django backend.\n\n'
            f'EMAIL_HOST={settings.EMAIL_HOST}\n'
            f'EMAIL_PORT={settings.EMAIL_PORT}\n'
            f'EMAIL_USE_TLS={settings.EMAIL_USE_TLS}\n'
            f'DEFAULT_FROM_EMAIL={settings.DEFAULT_FROM_EMAIL}\n'
        )

        sent = send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[address],
            fail_silently=False,
        )

        if sent == 1:
            self.stdout.write(self.style.SUCCESS(f'Sent test email to {address}.'))
        else:
            raise CommandError(f'send_mail returned {sent} (expected 1).')
