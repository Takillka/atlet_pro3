"""Роли пользователей и проверка доступа."""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

ADMIN, MANAGER = 'Администратор', 'Менеджер'
ROLES = (ADMIN, MANAGER)


def get_role(user):
    """Возвращает роль пользователя или None."""
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.groups.filter(name=ADMIN).exists():
        return ADMIN
    if user.groups.filter(name=MANAGER).exists():
        return MANAGER
    return None


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Без входа — на страницу входа, чужая роль — 403."""
    allowed_roles = ROLES

    def test_func(self):
        return get_role(self.request.user) in self.allowed_roles


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = (ADMIN,)


def role_context(request):
    """Роль доступна во всех шаблонах."""
    role = get_role(request.user)
    return {'role': role, 'is_admin': role == ADMIN}
