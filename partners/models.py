from django.db import models
from django.db.models import Sum


class PartnerType(models.Model):
    name = models.CharField('Наименование', max_length=50, unique=True)

    class Meta:
        db_table = 'partner_type'
        verbose_name = 'Тип партнёра'
        verbose_name_plural = 'Типы партнёров'

    def __str__(self):
        return self.name


class Partner(models.Model):
    partner_type = models.ForeignKey(PartnerType, on_delete=models.PROTECT,
                                     db_column='id_partner_type', verbose_name='Тип партнёра')
    company_name = models.CharField('Наименование компании', max_length=255)
    legal_address = models.CharField('Юридический адрес', max_length=255)
    inn = models.CharField('ИНН', max_length=12)
    director_name = models.CharField('ФИО директора', max_length=150)
    phone = models.CharField('Телефон', max_length=20)
    email = models.EmailField('Email', max_length=100)
    rating = models.PositiveIntegerField('Рейтинг')

    class Meta:
        db_table = 'partner'
        verbose_name = 'Партнёр'
        verbose_name_plural = 'Партнёры'

    def __str__(self):
        return f'{self.partner_type} | {self.company_name}'

    def get_total_sales(self):
        # Сумма количества всей реализованной продукции; None, если продаж нет
        # В списке и карточке сумма уже посчитана аннотацией total_qty
        if hasattr(self, 'total_qty'):
            return self.total_qty or 0
        total = self.sales.aggregate(total=Sum('quantity'))['total']
        return total or 0

    def get_discount(self):
        # Пороги скидки по общему объёму продаж за весь период
        total_sales = self.get_total_sales()
        if total_sales < 10000:
            return 0
        if total_sales < 50000:
            return 5
        if total_sales < 300000:
            return 10
        return 15


class ProductType(models.Model):
    name = models.CharField('Наименование', max_length=100, unique=True)
    type_coefficient = models.DecimalField('Коэффициент типа', max_digits=6, decimal_places=2)

    class Meta:
        db_table = 'product_type'
        verbose_name = 'Тип продукции'
        verbose_name_plural = 'Типы продукции'

    def __str__(self):
        return self.name


class MaterialType(models.Model):
    name = models.CharField('Наименование', max_length=100, unique=True)
    defect_percent = models.DecimalField('Процент брака', max_digits=5, decimal_places=4)

    class Meta:
        db_table = 'material_type'
        verbose_name = 'Тип материала'
        verbose_name_plural = 'Типы материалов'

    def __str__(self):
        return self.name


class Product(models.Model):
    product_type = models.ForeignKey(ProductType, on_delete=models.PROTECT,
                                     db_column='id_product_type', verbose_name='Тип продукции')
    material_type = models.ForeignKey(MaterialType, on_delete=models.PROTECT,
                                      db_column='id_material_type', verbose_name='Тип материала')
    article = models.CharField('Артикул', max_length=20, unique=True)
    name = models.CharField('Наименование', max_length=255)
    min_partner_price = models.DecimalField('Мин. стоимость для партнёра',
                                            max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'product'
        verbose_name = 'Продукция'
        verbose_name_plural = 'Продукция'

    def __str__(self):
        return self.name


class PartnerProduct(models.Model):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='sales',
                                db_column='id_partner', verbose_name='Партнёр')
    product = models.ForeignKey(Product, on_delete=models.PROTECT,
                                db_column='id_product', verbose_name='Продукция')
    quantity = models.PositiveIntegerField('Количество')
    sale_date = models.DateField('Дата продажи')

    class Meta:
        db_table = 'partner_product'
        verbose_name = 'Продажа партнёра'
        verbose_name_plural = 'Продажи партнёров'

    def __str__(self):
        return f'{self.partner} — {self.product} ({self.quantity})'


class LoginLog(models.Model):
    """Журнал входов: отдельная таблица без связей."""
    username = models.CharField('Логин', max_length=150)
    role = models.CharField('Роль', max_length=30, blank=True)
    entry_point = models.CharField('Точка входа', max_length=20)
    is_success = models.BooleanField('Успешно')
    ip_address = models.GenericIPAddressField('IP-адрес', null=True)
    created_at = models.DateTimeField('Дата и время', auto_now_add=True)

    class Meta:
        db_table = 'login_log'
        ordering = ['-created_at']
        verbose_name = 'Запись журнала'
        verbose_name_plural = 'Журнал входов'
