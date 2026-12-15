"""Запись входов на сайт и в админ-панель."""
import logging

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db import DatabaseError
from django.dispatch import receiver

from .models import LoginLog
from .roles import get_role

logger = logging.getLogger(__name__)


def write_log(request, username, role, is_success):
    try:
        is_admin_page = request is not None and request.path.startswith('/admin/')
        LoginLog.objects.create(
            username=username[:150], role=role, is_success=is_success,
            entry_point='Админ-панель' if is_admin_page else 'Сайт',
            ip_address=request.META.get('REMOTE_ADDR') if request else None)
    except DatabaseError:
        logger.exception('Не удалось записать вход')  # вход не должен срываться


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    write_log(request, user.get_username(), get_role(user) or '', True)


@receiver(user_login_failed)
def on_fail(sender, credentials, request=None, **kwargs):
    write_log(request, credentials.get('username', ''), '', False)
