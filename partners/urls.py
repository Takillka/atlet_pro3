from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = 'partners'

urlpatterns = [
    path('', views.PartnerListView.as_view(), name='partner_list'),
    path('add/', views.PartnerCreateView.as_view(), name='partner_create'),
    path('<int:pk>/sales/', views.PartnerDetailView.as_view(), name='partner_detail'),
    path('<int:pk>/edit/', views.PartnerUpdateView.as_view(), name='partner_edit'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('calculator/', views.calculator, name='calculator'),
    path('stats/', views.StatsView.as_view(), name='stats'),
    path('home/', views.HomeView.as_view(), name='home'),
    path('sales/', views.SalesListView.as_view(), name='sales_list'),
    path('reference/', views.ReferenceView.as_view(), name='reference'),
    path('users/', views.UsersView.as_view(), name='users'),
    path('log/', views.LoginLogView.as_view(), name='login_log'),
    path('login/', views.SiteLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
]
