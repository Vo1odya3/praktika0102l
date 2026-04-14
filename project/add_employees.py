import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project.settings')
django.setup()

from django.contrib.auth.models import User
from django.db import connection
from compinv.models import Role, Subdivision, Sotrudnik


def fix_all_sequences():
    """Синхронизирует автоинкременты БД с реальными данными"""
    tables = [
        'auth_user', 'compinv_role', 'compinv_subdivision',
        'compinv_tehnikatype', 'compinv_manufacturer', 'compinv_status',
        'compinv_cabinet', 'compinv_complekt', 'compinv_sotrudnik',
        'compinv_tehnika', 'compinv_request', 'compinv_requestitem'
    ]
    with connection.cursor() as cursor:
        for table in tables:
            try:
                # Устанавливаем счётчик = MAX(id). Следующий INSERT получит MAX+1
                cursor.execute(
                    f"SELECT setval('{table}_id_seq', COALESCE((SELECT MAX(id) FROM {table}), 0), true);"
                )
                print(f"    {table}")
            except Exception:
                pass  # Таблица может ещё не существовать, это нормально
    print("Все последовательности выровнены.\n")


def main():
    fix_all_sequences()

    # 1. Роли
    roles = {
        'Админ': Role.objects.get_or_create(name='Админ')[0],
        'Менеджер': Role.objects.get_or_create(name='Менеджер')[0],
        'Сотрудник': Role.objects.get_or_create(name='Сотрудник')[0],
    }

    # 2. Подразделения
    subs = {
        'IT-отдел': Subdivision.objects.get_or_create(name='IT-отдел')[0],
        'Бухгалтерия': Subdivision.objects.get_or_create(name='Бухгалтерия')[0],
        'Отдел кадров': Subdivision.objects.get_or_create(name='Отдел кадров')[0],
        'Отдел продаж': Subdivision.objects.get_or_create(name='Отдел продаж')[0],
        'Руководство': Subdivision.objects.get_or_create(name='Руководство')[0],
    }

    # 3. Данные сотрудников: (логин, пароль, ФИО, должность, роль, отдел)
    employees_data = [
        ('Admin', 'Admin!', 'Смирнов Алексей Петрович', 'Системный администратор', roles['Админ'], 'IT-отдел'),
        ('ADMIN', 'ADMIN!', 'Кузнецова Мария Ивановна', 'Менеджер по технике', roles['Админ'], 'IT-отдел'),
        ('Man1', 'Man1!', 'Иванов Дмитрий Сергеевич', 'Разработчик ПО', roles['Менеджер'], 'IT-отдел'),
        ('Man2', 'Man2!', 'Петрова Анна Владимировна', 'Главный бухгалтер', roles['Менеджер'], 'Бухгалтерия'),
        ('Man3', 'Man3!', 'Сидоров Игорь Олегович', 'HR-специалист', roles['Менеджер'], 'Отдел кадров'),
        ('Co1', 'Co1!', 'Новикова Елена Дмитриевна', 'Менеджер по продажам', roles['Сотрудник'], 'Отдел продаж'),
        ('Co2', 'Co2!', 'Волков Андрей Николаевич', 'Генеральный директор', roles['Сотрудник'], 'Руководство'),
        ('Co3', 'Co3!', 'Морозова Татьяна Андреевна', 'Бизнес-аналитик', roles['Сотрудник'], 'IT-отдел'),
        ('Co4', 'Co4!', 'Лебедев Максим Игоревич', 'Техподдержка', roles['Сотрудник'], 'IT-отдел'),
        ('Co5', 'Co5!', 'Соколова Ольга Павловна', 'Делопроизводитель', roles['Сотрудник'], 'Отдел кадров'),
    ]

    created_count = 0
    print("Создаём сотрудников...")
    for username, pwd, full_name, job_title, role, sub_key in employees_data:
        try:
            user, user_created = User.objects.get_or_create(username=username)
            if user_created:
                user.set_password(pwd)
                parts = full_name.split()
                user.last_name = parts[0] if parts else ''
                user.first_name = parts[1] if len(parts) > 1 else ''
                user.is_staff = role.name in ['Админ', 'Менеджер']
                user.save()
            else:
                print(f"Пользователь @{username} уже существует.")

            sotrudnik, sotr_created = Sotrudnik.objects.get_or_create(
                user=user,
                defaults={
                    'full_name': full_name,
                    'job_title': job_title,
                    'role': role,
                    'subdivision': subs[sub_key]
                }
            )

            if sotr_created:
                print(f"{full_name:30} | @{username:15} | Роль: {role.name:9}")
                created_count += 1
            else:
                print(f"⏭️ Профиль @{username} уже привязан.")

        except Exception as e:
            print(f"❌ Ошибка с {full_name}: {e}")

    print(f"\nГотово! Создано/проверено: {created_count} сотрудников.")


if __name__ == '__main__':
    main()