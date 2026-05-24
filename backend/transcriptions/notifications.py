"""Outbound email helpers.

All email side effects go through this module so they can be tested or
swapped out independently of the view code. Failures are logged but never
re-raised (with one exception: the password-reset email, which the caller
checks via `silent=False`) so that, for example, a Gmail outage cannot
break task assignment.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Iterable

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import Task

logger = logging.getLogger(__name__)


def _send(subject: str, body: str, recipients: Iterable[str], *, silent: bool = True) -> int:
    cleaned = [r for r in recipients if r]
    if not cleaned:
        return 0
    try:
        return send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=cleaned,
            fail_silently=False,
        )
    except Exception:
        logger.exception('Failed to send email to %s', cleaned)
        if not silent:
            raise
        return 0


def _format_task_body(task: Task, assigner: User | None) -> str:
    lines = [
        f'Title: {task.title}',
    ]
    if task.description:
        lines.append('')
        lines.append('Description:')
        lines.append(task.description)
    lines.append('')
    lines.append(f'Priority: {task.get_priority_display()}')
    lines.append(f'Due date: {task.due_date.isoformat() if task.due_date else "Not set"}')
    if assigner is not None:
        from_label = assigner.get_full_name() or assigner.username
        lines.append(f'Assigned by: {from_label}')
    lines.append('')
    lines.append(f'Open the app: {settings.FRONTEND_BASE_URL}')
    return '\n'.join(lines)


def send_task_assigned_email(task: Task) -> None:
    """Notify the assignee that a new task was assigned to them."""
    assignee = task.assigned_to
    if assignee is None or not assignee.email:
        return
    assigner = task.assigned_from
    subject = f'[Voice-to-Task] New task: {task.title}'
    body = (
        f'Hi {assignee.first_name or assignee.username},\n\n'
        'A new task has been assigned to you:\n\n'
        + _format_task_body(task, assigner)
    )
    _send(subject, body, [assignee.email])


def send_task_due_soon_email(task: Task, days_until_due: int) -> None:
    """Reminder: a task assigned to this user is due within `days_until_due` days."""
    assignee = task.assigned_to
    if assignee is None or not assignee.email:
        return
    when = 'today' if days_until_due == 0 else f'in {days_until_due} day(s)'
    subject = f'[Voice-to-Task] Task due {when}: {task.title}'
    body = (
        f'Hi {assignee.first_name or assignee.username},\n\n'
        f'Reminder: this task is due {when}.\n\n'
        + _format_task_body(task, task.assigned_from)
    )
    _send(subject, body, [assignee.email])


def send_password_reset_email(user: User) -> bool:
    """Send a password-reset email. Returns True if at least one message was sent."""
    if not user.email:
        return False
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = (
        f'{settings.FRONTEND_BASE_URL.rstrip("/")}'
        f'{settings.PASSWORD_RESET_PATH}'
        f'?uid={uidb64}&token={token}'
    )
    subject = '[Voice-to-Task] Reset your password'
    body = (
        f'Hi {user.first_name or user.username},\n\n'
        'We received a request to reset your password. '
        'If you did not request this, you can safely ignore this email.\n\n'
        f'Reset your password here:\n{reset_url}\n\n'
        'This link will expire after it has been used or after a few days.\n'
    )
    return _send(subject, body, [user.email], silent=False) == 1
