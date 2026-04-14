"""
Модульные тесты для модуля авторизации.
Тест-кейсы: TC-AUTH-01, TC-AUTH-02
"""

from compinv.models import Sotrudnik, Role
from django.contrib.auth.models import User
from django.contrib.messages import get_messages  # ← ДОБАВИТЬ ЭТУ СТРОКУ
from django.test import TestCase
from django.urls import reverse


class AuthTests(TestCase):
    """
    Тесты модуля авторизации системы compinv.
    Наследуемся от TestCase для использования тестовой БД.
    """

    def setUp(self):
        """
        Подготовка тестовых данных перед каждым тестом.
        Выполняется автоматически перед каждым test_* методом.
        """
        # Создаём роль Админ
        self.role_admin = Role.objects.create(name='Админ')

        # Создаём пользователя с известными учётными данными
        self.user = User.objects.create_user(
            username='admin',
            password='admin123',
            email='admin@test.com'
        )

        # Создаём профиль сотрудника, привязанный к пользователю
        self.employee = Sotrudnik.objects.create(
            user=self.user,
            full_name='Администратор Систем',
            job_title='Системный администратор',
            role=self.role_admin
        )

    def test_login_success(self):
        """
        TC-AUTH-01: Успешная авторизация пользователя.
        """
        # Отправляем POST-запрос на страницу входа с верными данными
        response = self.client.post(
            reverse('compinv:login'),
            {
                'username': 'admin',
                'password': 'admin123'
            },
            follow=True
        )

        # === ПРОВЕРКИ ===

        # 1. Пользователь успешно авторизован (статус 200 после редиректа)
        self.assertEqual(response.status_code, 200)

        # 2. Происходит перенаправление на главную страницу /
        self.assertRedirects(response, reverse('compinv:home'))

        # 3. Пользователь аутентифицирован в сессии
        self.assertTrue('_auth_user_id' in self.client.session)
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.id)

        # 4. Отображается сообщение «Добро пожаловать, admin!»
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(len(messages) > 0)
        self.assertEqual(str(messages[0]), 'Добро пожаловать, admin!')

        # 5. В контексте есть пользователь
        self.assertEqual(response.context['user'], self.user)

    def test_login_failure_wrong_password(self):
        """
        TC-AUTH-02: Авторизация с неверными учётными данными.
        """
        # Отправляем POST-запрос с неверным паролем
        response = self.client.post(
            reverse('compinv:login'),
            {
                'username': 'admin',
                'password': 'wrongpassword'
            }
        )

        # === ПРОВЕРКИ ===

        # 1. Авторизация не выполнена (остаёмся на странице входа, статус 200)
        self.assertEqual(response.status_code, 200)

        # 2. Используется шаблон страницы входа
        self.assertTemplateUsed(response, 'auth/login.html')

        # 3. Пользователь НЕ аутентифицирован в сессии
        self.assertNotIn('_auth_user_id', self.client.session)

        # 4. Отображается сообщение об ошибке «Неверный логин или пароль»
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(len(messages) > 0)
        self.assertEqual(str(messages[0]), 'Неверный логин или пароль')

        # 5. Метод GET на login возвращает страницу входа
        get_response = self.client.get(reverse('compinv:login'))
        self.assertEqual(get_response.status_code, 200)

    def test_login_failure_wrong_username(self):
        """
        Дополнительный тест: авторизация с несуществующим пользователем.
        """
        response = self.client.post(
            reverse('compinv:login'),
            {
                'username': 'nonexistent',
                'password': 'admin123'
            }
        )

        # Проверяем, что авторизация не удалась
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'auth/login.html')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout(self):
        """
        Дополнительный тест: выход из системы.
        """
        # Сначала входим
        self.client.login(username='admin', password='admin123')

        # Проверяем, что вошли
        self.assertIn('_auth_user_id', self.client.session)

        # Выходим
        response = self.client.get(reverse('compinv:logout'))

        # Проверяем перенаправление на страницу входа
        self.assertRedirects(response, reverse('compinv:login'))

        # Проверяем, что сессия очищена
        self.assertNotIn('_auth_user_id', self.client.session)
