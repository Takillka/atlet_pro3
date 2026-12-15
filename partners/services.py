import csv
import math
from pathlib import Path

from .models import MaterialType, ProductType


def calculate_material(product_type_id, material_type_id, product_count, param_one, param_two):
    """Возвращает целое количество материала для выпуска продукции
    с учётом брака или -1, если входные данные неверны."""
    # bool — подкласс int, поэтому True/False отсекаются отдельно
    ids_and_count = (product_type_id, material_type_id, product_count)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in ids_and_count):
        return -1
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in (param_one, param_two)):
        return -1
    if product_count <= 0 or param_one <= 0 or param_two <= 0:
        return -1

    try:
        product_type = ProductType.objects.get(pk=product_type_id)
        material_type = MaterialType.objects.get(pk=material_type_id)
    except (ProductType.DoesNotExist, MaterialType.DoesNotExist):
        return -1

    material_per_unit = param_one * param_two * float(product_type.type_coefficient)
    material_total = material_per_unit * product_count
    # Процент брака хранится в процентах (0.50 означает 0.5 %), поэтому делим на 100
    material_with_defect = material_total * (1 + float(material_type.defect_percent) / 100)
    return math.ceil(material_with_defect)


def save_csv(file_name, header, rows):
    """Сохраняет CSV в «Документы». Возвращает (успех, сообщение)."""
    folder = Path.home() / 'Documents'
    path = folder / file_name
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # utf-8-sig и «;» нужны, чтобы Excel правильно показал русский текст
        with open(path, 'w', newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file, delimiter=';')
            writer.writerow(header)
            for row in rows:  # запись по одной строке
                writer.writerow(row)
    except PermissionError:
        return False, f'Не удалось сохранить «{file_name}»: закройте файл (например, в Excel) и повторите.'
    except OSError as error:
        return False, f'Не удалось сохранить «{file_name}»: {error.strerror}.'
    return True, f'Список сохранён в файл {path} (строк: {len(rows)}).'
