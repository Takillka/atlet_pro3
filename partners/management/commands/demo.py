"""python manage.py demo — пользователи, роли и пример данных."""
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from partners.models import (MaterialType, Partner, PartnerProduct, PartnerType,
                             Product, ProductType)


class Command(BaseCommand):
    def handle(self, *args, **options):
        for login, password, role in (('admin', 'Admin12345', 'Администратор'),
                                      ('manager', 'Manager12345', 'Менеджер'),
                                      ('manager2', 'Manager12345', 'Менеджер')):
            user, created = User.objects.get_or_create(username=login)
            if created:
                user.set_password(password)
                user.is_staff = user.is_superuser = login == 'admin'
                user.save()
                user.groups.add(Group.objects.get_or_create(name=role)[0])
        if Partner.objects.exists():
            return
        types = [PartnerType.objects.get_or_create(name=n)[0] for n in ('ООО', 'ЗАО', 'ИП', 'ПАО')]
        kinds = [ProductType.objects.get_or_create(name=n, type_coefficient=k)[0]
                 for n, k in (('Мячи', 1.2), ('Силовой инвентарь', 2.5), ('Коврики', 1.5))]
        materials = [MaterialType.objects.get_or_create(name=n, defect_percent=d)[0]
                     for n, d in (('Резина', 0.5), ('Сталь', 0.3), ('Текстиль', 0.8))]
        products = [Product.objects.create(article=f'AP-{i + 1}', name=n, product_type=kinds[i],
                                           material_type=materials[i], min_partner_price=price)
                    for i, (n, price) in enumerate((('Мяч футбольный', 1200),
                                                    ('Гантель 10 кг', 2500),
                                                    ('Коврик для йоги', 900)))]
        for i, (name, quantity) in enumerate((('Спорт-Мир', 55000), ('Чемпион', 12000),
                                              ('Фитнес Лайн', 3000))):
            partner = Partner.objects.create(
                partner_type=types[i], company_name=name, legal_address='г. Абакан',
                inn=f'190100000{i}', director_name='Иванов Иван Иванович',
                phone='+7 913 000-00-00', email='info@sport.ru', rating=5 + i)
            PartnerProduct.objects.create(partner=partner, product=products[i],
                                          quantity=quantity, sale_date=f'2026-11-0{i + 1}')
        self.stdout.write('Готово: admin, manager, manager2 и пример данных.')
