"""Теги и фильтры: счётчик партнёров, боковая панель, форматирование."""
from django import template
from django.db.models import Sum

from partners.models import Partner

register = template.Library()


@register.simple_tag
def total_partners():
    """Simple tag: общее количество партнёров."""
    return Partner.objects.count()


@register.inclusion_tag('partners/tags/top_partners.html')
def show_top_partners(count=5):
    """Inclusion tag: партнёры с наибольшим объёмом продаж."""
    partners = (Partner.objects
                .annotate(total_qty=Sum('sales__quantity'))
                .filter(total_qty__gt=0)
                .order_by('-total_qty')[:count])
    return {'partners': partners}


@register.filter
def rubles(value):
    """Filter: 12500 -> 12 500,00 ₽."""
    try:
        text = f'{float(value):,.2f}'
    except (ValueError, TypeError):
        return value
    return text.replace(',', '\u00a0').replace('.', ',') + '\u00a0₽'


@register.filter
def pieces(value):
    """Filter: 12500 -> 12 500 шт."""
    try:
        text = f'{int(value):,}'
    except (ValueError, TypeError):
        return value
    return text.replace(',', '\u00a0') + '\u00a0шт.'
