"""Представления приложения partners: CBV для списков, карточки и форм."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.db.models import Count, Prefetch, Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .decorators import log_view
from .forms import PartnerForm
from .mixins import CsvExportMixin, DatabaseErrorMixin
from .models import (LoginLog, MaterialType, Partner, PartnerProduct, PartnerType,
                     Product, ProductType)
from .roles import (ADMIN, ROLES, AdminRequiredMixin, RoleRequiredMixin,
                    get_role)
from .services import calculate_material


def get_id(request, name):
    """Возвращает числовой GET-параметр строкой или пустую строку."""
    value = request.GET.get(name, '')
    return value if value.isdecimal() else ''


class PartnerListView(RoleRequiredMixin, DatabaseErrorMixin, CsvExportMixin, ListView):
    """Список партнёров с поиском, фильтром по типу и пагинацией."""
    model = Partner
    template_name = 'partners/partner_list.html'
    context_object_name = 'partners'
    paginate_by = 9
    file_name = 'partners.csv'
    header = ('Тип', 'Наименование', 'Директор', 'Телефон', 'Рейтинг', 'Скидка, %')

    def row(self, p):
        return (p.partner_type.name, p.company_name, p.director_name, p.phone,
                p.rating, p.get_discount())

    def get_template_names(self):
        # Для поиска без перезагрузки отдаётся только блок карточек
        if self.request.GET.get('partial'):
            return ['partners/partner_cards.html']
        return [self.template_name]

    def get_queryset(self):
        # total_qty считается одним запросом вместо запроса на каждую карточку
        queryset = (super().get_queryset()
                    .select_related('partner_type')
                    .annotate(total_qty=Sum('sales__quantity'))
                    .order_by('company_name', 'pk'))
        query = self.request.GET.get('q', '').strip()
        type_id = get_id(self.request, 'type')
        if query:
            queryset = queryset.filter(Q(company_name__icontains=query)
                                       | Q(director_name__icontains=query))
        if type_id:
            queryset = queryset.filter(partner_type_id=type_id)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['partner_types'] = PartnerType.objects.order_by('name')
        context['search_query'] = self.request.GET.get('q', '').strip()
        context['selected_type'] = get_id(self.request, 'type')
        return context


class PartnerDetailView(RoleRequiredMixin, DatabaseErrorMixin, CsvExportMixin, DetailView):
    """Карточка партнёра с историей продаж."""
    model = Partner
    template_name = 'partners/partner_detail.html'
    context_object_name = 'partner'
    file_name = 'partner_sales.csv'
    header = ('Продукция', 'Количество', 'Дата продажи')

    def export_items(self):
        return self.get_object().sales.all()

    def row(self, s):
        return (s.product.name, s.quantity, s.sale_date.strftime('%d.%m.%Y'))

    def get_queryset(self):
        sales = PartnerProduct.objects.select_related('product').order_by('-sale_date')
        return (super().get_queryset()
                .select_related('partner_type')
                .prefetch_related(Prefetch('sales', queryset=sales))
                .annotate(total_qty=Sum('sales__quantity')))


class PartnerFormMixin(DatabaseErrorMixin):
    """Общие настройки форм добавления и редактирования партнёра."""
    model = Partner
    form_class = PartnerForm
    template_name = 'partners/partner_form.html'
    success_url = reverse_lazy('partners:partner_list')
    page_title = ''
    success_text = ''

    def form_valid(self, form):
        # Проверка роли в самом методе изменения данных
        if get_role(self.request.user) != ADMIN:
            raise PermissionDenied
        response = super().form_valid(form)
        messages.success(self.request,
                         self.success_text.format(self.object.company_name))
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Данные не сохранены. Исправьте выделенные поля.')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = self.page_title
        return context


class PartnerCreateView(AdminRequiredMixin, PartnerFormMixin, CreateView):
    """Добавление партнёра."""
    page_title = 'Добавление партнёра'
    success_text = 'Партнёр «{}» добавлен.'


class PartnerUpdateView(AdminRequiredMixin, PartnerFormMixin, UpdateView):
    """Редактирование партнёра."""
    page_title = 'Редактирование партнёра'
    success_text = 'Изменения партнёра «{}» сохранены.'


class ProductListView(AdminRequiredMixin, DatabaseErrorMixin, CsvExportMixin, ListView):
    """Таблица продукции с поиском и фильтром по типу."""
    model = Product
    template_name = 'partners/product_list.html'
    context_object_name = 'products'
    paginate_by = 10
    file_name = 'products.csv'
    header = ('Артикул', 'Наименование', 'Тип', 'Материал', 'Мин. стоимость')

    def row(self, p):
        return (p.article, p.name, p.product_type, p.material_type, p.min_partner_price)

    def get_queryset(self):
        queryset = (super().get_queryset()
                    .select_related('product_type', 'material_type')
                    .order_by('name', 'pk'))
        query = self.request.GET.get('q', '').strip()
        type_id = get_id(self.request, 'type')
        if query:
            queryset = queryset.filter(Q(name__icontains=query)
                                       | Q(article__icontains=query))
        if type_id:
            queryset = queryset.filter(product_type_id=type_id)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product_types'] = ProductType.objects.order_by('name')
        context['search_query'] = self.request.GET.get('q', '').strip()
        context['selected_type'] = get_id(self.request, 'type')
        return context


class StatsView(AdminRequiredMixin, DatabaseErrorMixin, TemplateView):
    """Карточки статистики и таблица по типам партнёров."""
    template_name = 'partners/stats.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['partner_types'] = (PartnerType.objects
                                    .annotate(partners_count=Count('partner'))
                                    .order_by('name'))
        context['products_count'] = Product.objects.count()
        context['sold_total'] = (PartnerProduct.objects
                                 .aggregate(total=Sum('quantity'))['total'] or 0)
        return context


@log_view
@login_required
def calculator(request):
    """Расчёт материала. Оставлен FBV: форма не связана с одной моделью."""
    if get_role(request.user) is None:
        raise PermissionDenied
    result = defect = None
    if request.method == 'POST':
        try:
            result = calculate_material(
                int(request.POST.get('product_type', '')),
                int(request.POST.get('material_type', '')),
                int(request.POST.get('quantity', '')),
                float(request.POST.get('param1', '')),
                float(request.POST.get('param2', '')),
            )
            if result != -1:
                defect = MaterialType.objects.get(
                    pk=request.POST['material_type']).defect_percent
        except (ValueError, OverflowError):
            result = -1
        except DatabaseError:
            return render(request, 'partners/error.html', status=500)
    return render(request, 'partners/calculator.html', {
        'product_types': ProductType.objects.all(),
        'material_types': MaterialType.objects.all(),
        'result': result,
        'defect': defect,
    })


class SiteLoginView(LoginView):
    template_name = 'partners/login.html'


class HomeView(RoleRequiredMixin, DatabaseErrorMixin, TemplateView):
    template_name = 'partners/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['products_count'] = Product.objects.count()
        context['sold_total'] = PartnerProduct.objects.aggregate(t=Sum('quantity'))['t'] or 0
        context['last_sales'] = (PartnerProduct.objects.select_related('partner', 'product')
                                 .order_by('-sale_date')[:5])
        return context


class SalesListView(AdminRequiredMixin, DatabaseErrorMixin, CsvExportMixin, ListView):
    """Все продажи: поиск по продукции, фильтр по партнёру."""
    template_name = 'partners/sales_list.html'
    paginate_by = 10
    file_name = 'sales.csv'
    header = ('Партнёр', 'Продукция', 'Количество', 'Дата')

    def get_queryset(self):
        queryset = (PartnerProduct.objects.select_related('partner', 'product')
                    .order_by('-sale_date', 'pk'))
        query = self.request.GET.get('q', '').strip()
        partner_id = get_id(self.request, 'type')
        if query:
            queryset = queryset.filter(product__name__icontains=query)
        if partner_id:
            queryset = queryset.filter(partner_id=partner_id)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['partners'] = Partner.objects.order_by('company_name')
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_type'] = get_id(self.request, 'type')
        return context

    def row(self, s):
        return (s.partner.company_name, s.product.name, s.quantity,
                s.sale_date.strftime('%d.%m.%Y'))


class ReferenceView(AdminRequiredMixin, DatabaseErrorMixin, TemplateView):
    """Справочники типов с их ID."""
    template_name = 'partners/reference.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tables'] = [(model._meta.verbose_name_plural, model.objects.order_by('pk'))
                             for model in (PartnerType, ProductType, MaterialType)]
        return context


class UsersView(AdminRequiredMixin, DatabaseErrorMixin, ListView):
    """Просмотр пользователей и смена ролей."""
    template_name = 'partners/users.html'
    queryset = User.objects.order_by('username')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['rows'] = [(user, get_role(user)) for user in context['object_list']]
        context['roles'] = ROLES
        return context

    def post(self, request):
        if get_role(request.user) != ADMIN:
            raise PermissionDenied
        new_role = request.POST.get('role')
        try:
            user = User.objects.get(pk=int(request.POST.get('user_id', '')))
        except (ValueError, User.DoesNotExist):
            messages.error(request, 'Пользователь не найден. Обновите страницу.')
            return redirect('partners:users')
        if new_role not in ROLES:
            messages.error(request, 'Выберите роль из списка.')
        elif user == request.user and new_role != ADMIN:
            messages.error(request, 'Нельзя снять роль администратора у самого себя.')
        else:
            user.groups.set([Group.objects.get_or_create(name=new_role)[0]])
            user.is_staff = user.is_superuser = new_role == ADMIN
            user.save()
            messages.success(request, f'Пользователю «{user.username}» назначена роль «{new_role}».')
        return redirect('partners:users')


class LoginLogView(AdminRequiredMixin, DatabaseErrorMixin, ListView):
    template_name = 'partners/login_log.html'
    context_object_name = 'records'

    def get_queryset(self):
        return LoginLog.objects.all()[:200]
