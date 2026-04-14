"""
Модульные тесты для модуля управления техникой.
Тест-кейсы: TC-TEH-01, TC-TEH-02, TC-TEH-03
"""

from compinv.models import (
    Tehnika, TehnikaType, Manufacturer,
    Status, Sotrudnik, Role
)
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse


class TehnikaTests(TestCase):
    """
    Тесты модуля управления техникой системы CompInv.
    """

    def setUp(self):
        """
        Подготовка тестовых данных перед каждым тестом.
        Создаём справочники и пользователя-админа.
        """
        # Создаём справочники
        self.type_pc = TehnikaType.objects.create(name='Системный блок')
        self.type_monitor = TehnikaType.objects.create(name='Монитор')
        self.manufacturer_dell = Manufacturer.objects.create(name='Dell')
        self.manufacturer_samsung = Manufacturer.objects.create(name='Samsung')
        self.status_reserve = Status.objects.create(name='В резерве', is_active=True)
        self.status_active = Status.objects.create(name='В эксплуатации', is_active=True)
        self.status_repair = Status.objects.create(name='В ремонте', is_active=False)

        # Создаём роль Админ
        self.role_admin = Role.objects.create(name='Админ')

        # Создаём пользователя-админа
        self.admin_user = User.objects.create_user(
            username='admin',
            password='admin123',
            email='admin@test.com'
        )

        # Создаём профиль сотрудника
        self.admin_employee = Sotrudnik.objects.create(
            user=self.admin_user,
            full_name='Администратор Систем',
            job_title='Системный администратор',
            role=self.role_admin
        )

        # Создаём существующую технику для теста уникальности
        self.existing_tehnika = Tehnika.objects.create(
            inventory_number='INV-001',
            type=self.type_pc,
            manufacturer=self.manufacturer_dell,
            model_name='OptiPlex 3080',
            status=self.status_reserve
        )

    def test_create_tehnika_success(self):
        """
        TC-TEH-01: Успешное добавление техники с корректными данными.
        """
        # Авторизуемся как админ
        self.client.login(username='admin', password='admin123')

        # Отправляем POST-запрос на создание техники
        response = self.client.post(
            reverse('compinv:tehnika_create'),
            {
                'inventory_number': 'INV-TEST-001',
                'type': self.type_pc.id,
                'manufacturer': self.manufacturer_dell.id,
                'model_name': 'OptiPlex 3080',
                'status': self.status_reserve.id,
                'serial_number': 'SN-TEST-001',
                'cabinet': '',
                'complekt': '',
                'sotrudnik': '',
                'write_off_reason': '',
                'write_off_date': ''
            },
            follow=True
        )

        # === ПРОВЕРКИ ===

        # 1. Техника успешно добавлена (статус 200 после редиректа)
        self.assertEqual(response.status_code, 200)

        # 2. Отображается сообщение об успехе
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(len(messages) > 0)
        self.assertIn('INV-TEST-001', str(messages[0]))

        # 3. Новая запись существует в базе данных
        self.assertTrue(
            Tehnika.objects.filter(inventory_number='INV-TEST-001').exists()
        )

        # 4. Получаем созданную технику для проверки
        new_tehnika = Tehnika.objects.get(inventory_number='INV-TEST-001')

        # 5. Проверяем корректность сохранённых данных
        self.assertEqual(new_tehnika.type, self.type_pc)
        self.assertEqual(new_tehnika.manufacturer, self.manufacturer_dell)
        self.assertEqual(new_tehnika.model_name, 'OptiPlex 3080')
        self.assertEqual(new_tehnika.status, self.status_reserve)

    def test_unique_inventory_number(self):
        """
        TC-TEH-02: Проверка предотвращения дублирования инвентарного номера.
        """
        # Авторизуемся как админ
        self.client.login(username='admin', password='admin123')

        # Пытаемся создать технику с существующим инвентарным номером
        response = self.client.post(
            reverse('compinv:tehnika_create'),
            {
                'inventory_number': 'INV-001',  # Уже существует!
                'type': self.type_pc.id,
                'manufacturer': self.manufacturer_dell.id,
                'model_name': 'Another Model',
                'status': self.status_reserve.id,
                'serial_number': 'SN-TEST-002',
                'cabinet': '',
                'complekt': '',
                'sotrudnik': '',
                'write_off_reason': '',
                'write_off_date': ''
            }
        )

        # === ПРОВЕРКИ ===

        # 1. Сохранение не выполнено (остаёмся на форме, статус 200)
        self.assertEqual(response.status_code, 200)

        # 2. Используется шаблон формы
        self.assertTemplateUsed(response, 'tehnika/form.html')

        # 3. Проверяем, что форма в контексте содержит ошибки
        self.assertIn('form', response.context)
        self.assertTrue(response.context['form'].is_bound)
        self.assertFalse(response.context['form'].is_valid())

        # 4. Проверяем наличие ошибки в поле inventory_number
        self.assertIn('inventory_number', response.context['form'].errors)

        # 5. В базе данных не появилось дубликатов
        self.assertEqual(
            Tehnika.objects.filter(inventory_number='INV-001').count(),
            1  # Только оригинальная запись
        )

    def test_filter_by_status(self):
        """
        TC-TEH-03: Проверка фильтрации списка техники по статусу.
        """
        # Создаём технику с разными статусами
        Tehnika.objects.create(
            inventory_number='INV-RESERVE-001',
            type=self.type_pc,
            manufacturer=self.manufacturer_dell,
            model_name='PC Reserve 1',
            status=self.status_reserve
        )
        Tehnika.objects.create(
            inventory_number='INV-RESERVE-002',
            type=self.type_pc,
            manufacturer=self.manufacturer_dell,
            model_name='PC Reserve 2',
            status=self.status_reserve
        )
        Tehnika.objects.create(
            inventory_number='INV-ACTIVE-001',
            type=self.type_monitor,
            manufacturer=self.manufacturer_samsung,
            model_name='Monitor Active 1',
            status=self.status_active
        )
        Tehnika.objects.create(
            inventory_number='INV-REPAIR-001',
            type=self.type_pc,
            manufacturer=self.manufacturer_dell,
            model_name='PC Repair 1',
            status=self.status_repair
        )

        # Авторизуемся
        self.client.login(username='admin', password='admin123')

        # Запрашиваем список техники с фильтром по статусу "В резерве"
        response = self.client.get(
            reverse('compinv:tehnika_list'),
            {'status': self.status_reserve.id}
        )

        # === ПРОВЕРКИ ===

        # 1. Страница загрузилась успешно
        self.assertEqual(response.status_code, 200)

        # 2. Используется правильный шаблон
        self.assertTemplateUsed(response, 'tehnika/list.html')

        # 3. В контексте есть список техники
        self.assertIn('tehnika_list', response.context)

        # 4. Получаем отфильтрованный список
        tehnika_list = response.context['tehnika_list']

        # 5. В списке только техника со статусом "В резерве"
        for item in tehnika_list:
            self.assertEqual(item.status, self.status_reserve)

        # 6. Количество записей соответствует количеству техники в резерве
        self.assertEqual(len(tehnika_list), 3)  # INV-001 + INV-RESERVE-001 + INV-RESERVE-002

        # 7. В списке отсутствуют записи с другими статусами
        inventory_numbers = [t.inventory_number for t in tehnika_list]
        self.assertNotIn('INV-ACTIVE-001', inventory_numbers)
        self.assertNotIn('INV-REPAIR-001', inventory_numbers)

    def test_filter_by_status_active(self):
        """
        Дополнительный тест: фильтрация по статусу "В эксплуатации".
        """
        # Создаём технику
        Tehnika.objects.create(
            inventory_number='INV-ACTIVE-001',
            type=self.type_pc,
            manufacturer=self.manufacturer_dell,
            model_name='PC Active',
            status=self.status_active
        )

        self.client.login(username='admin', password='admin123')

        response = self.client.get(
            reverse('compinv:tehnika_list'),
            {'status': self.status_active.id}
        )

        tehnika_list = response.context['tehnika_list']

        # Проверяем, что только активная техника
        for item in tehnika_list:
            self.assertEqual(item.status, self.status_active)

    def test_search_by_inventory_number(self):
        """
        Дополнительный тест: поиск техники по инвентарному номеру.
        """
        self.client.login(username='admin', password='admin123')

        response = self.client.get(
            reverse('compinv:tehnika_list'),
            {'search': 'INV-001'}
        )

        tehnika_list = response.context['tehnika_list']

        # Проверяем, что найдена техника с INV-001
        self.assertTrue(
            any(t.inventory_number == 'INV-001' for t in tehnika_list)
        )
