"""Собственные декораторы для FBV."""
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def log_view(view):
    """Записывает в журнал каждый вызов представления."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        logger.info('Вызвано представление %s (%s)', view.__name__, request.method)
        return view(request, *args, **kwargs)
    return wrapper
