from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('partners/', include('partners.urls')),
    # Главная страница сайта сразу открывает список партнёров
    path('', RedirectView.as_view(url='/partners/home/', permanent=False)),
]
