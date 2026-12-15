"""Собственные миксины приложения."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.shortcuts import redirect, render

from .roles import ADMIN, get_role
from .services import save_csv


class DatabaseErrorMixin:
    """Показывает понятную страницу вместо сбоя при ошибке базы данных."""

    def dispatch(self, request, *args, **kwargs):
        try:
            response = super().dispatch(request, *args, **kwargs)
            # Шаблон рендерится здесь, чтобы поймать и отложенные запросы
            if hasattr(response, 'render'):
                response.render()
            return response
        except DatabaseError:
            return render(request, 'partners/error.html', status=500)


class CsvExportMixin:
    """POST сохраняет текущий отфильтрованный список в CSV (только админ)."""
    file_name, header = 'export.csv', ()

    def post(self, request, *args, **kwargs):
        if get_role(request.user) != ADMIN:
            raise PermissionDenied
        rows = [self.row(item) for item in self.export_items()]
        ok, text = save_csv(self.file_name, self.header, rows)
        (messages.success if ok else messages.error)(request, text)
        return redirect(request.get_full_path().replace('&partial=1', ''))

    def export_items(self):
        return self.get_queryset()
