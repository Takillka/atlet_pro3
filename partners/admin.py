from django.contrib import admin

from .models import LoginLog, MaterialType, Partner, PartnerProduct, PartnerType, Product, ProductType

admin.site.register([PartnerType, Partner, ProductType, MaterialType, Product, PartnerProduct])


@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    """Журнал только для чтения."""
    list_display = ('created_at', 'username', 'role', 'entry_point', 'is_success', 'ip_address')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
