from django.contrib.auth.models import User
from django.db import models


class Role(models.Model):
    name = models.CharField("Название роли", max_length=50, unique=True, blank=True)

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Роль"
        verbose_name_plural = "Роли"
        ordering = ['name']


class TehnikaType(models.Model):
    name = models.CharField("Тип техники", max_length=100, blank=True)

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Тип техники"
        verbose_name_plural = "Типы техники"


class Manufacturer(models.Model):
    name = models.CharField("Производитель", max_length=100, blank=True)

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Производитель"
        verbose_name_plural = "Производители"


class Status(models.Model):
    name = models.CharField("Статус", max_length=100, blank=True)
    is_active = models.BooleanField("В эксплуатации", default=True)

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Статус"
        verbose_name_plural = "Статусы"


class Subdivision(models.Model):
    name = models.CharField("Название", max_length=100, blank=True)

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Подразделение"
        verbose_name_plural = "Подразделения"


class Cabinet(models.Model):
    name = models.CharField("Номер/Название", max_length=100, blank=True)
    subdivision = models.ForeignKey(Subdivision, on_delete=models.CASCADE, verbose_name="Подразделение")

    def __str__(self): return f"{self.name} ({self.subdivision})"

    class Meta:
        verbose_name = "Кабинет"
        verbose_name_plural = "Кабинеты"


class Complekt(models.Model):
    name = models.CharField("Название комплекта", max_length=100, blank=True)
    cabinet = models.ForeignKey(Cabinet, on_delete=models.CASCADE, verbose_name="Расположение")

    def __str__(self): return self.name

    class Meta:
        verbose_name = "Комплект (РМ)"
        verbose_name_plural = "Комплекты"


class Sotrudnik(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Пользователь")
    full_name = models.CharField("ФИО", max_length=255)
    job_title = models.CharField("Должность", max_length=100)
    subdivision = models.ForeignKey(Subdivision, on_delete=models.CASCADE, null=True, blank=True,
                                    verbose_name="Подразделение")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, verbose_name="Роль")

    def __str__(self): return self.full_name

    def is_manager(self): return self.role.name.lower() == 'менеджер'

    def is_admin(self): return self.role.name.lower() == 'админ'

    def is_employee(self): return self.role.name.lower() == 'сотрудник'

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"


class Tehnika(models.Model):
    inventory_number = models.CharField("Инвентарный номер", max_length=50, unique=True, db_index=True)
    serial_number = models.CharField("Серийный номер", max_length=100, blank=True)
    type = models.ForeignKey(TehnikaType, on_delete=models.CASCADE, verbose_name="Тип")
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.CASCADE, verbose_name="Производитель")
    model_name = models.CharField("Модель", max_length=100)
    status = models.ForeignKey(Status, on_delete=models.PROTECT, verbose_name="Статус")
    cabinet = models.ForeignKey(Cabinet, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Кабинет")
    complekt = models.ForeignKey(Complekt, on_delete=models.SET_NULL, null=True, blank=True,
                                 verbose_name="В составе комплекта")
    sotrudnik = models.ForeignKey(Sotrudnik, on_delete=models.SET_NULL, null=True, blank=True,
                                  verbose_name="Закреплена за")
    write_off_reason = models.TextField("Причина списания", blank=True, null=True)
    write_off_date = models.DateField("Дата списания", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self): return f"{self.type} {self.model_name} ({self.inventory_number})"

    class Meta:
        verbose_name = "Единица техники"
        verbose_name_plural = "Техника"
        ordering = ['-created_at']


class Request(models.Model):
    class ReqStatus(models.TextChoices):
        NEW = 'new', 'Новый'
        APPROVED = 'approved', 'Принят'
        REJECTED = 'rejected', 'Отклонен'
        COMPLETED = 'completed', 'Выполнен'

    employee = models.ForeignKey(Sotrudnik, on_delete=models.CASCADE, verbose_name="Сотрудник", related_name='requests')
    description = models.TextField("Описание/Причина")
    status = models.CharField("Статус", max_length=20, choices=ReqStatus.choices, default=ReqStatus.NEW)
    manager_comment = models.TextField("Комментарий менеджера", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Заявка #{self.id} от {self.employee.full_name}"

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        ordering = ['-created_at']


class RequestItem(models.Model):
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name='items')
    tehnika = models.ForeignKey(Tehnika, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Техника")
    description = models.CharField("Описание потребности", max_length=255, blank=True, null=True)

    class Meta:
        verbose_name = "Позиция заявки"
        verbose_name_plural = "Позиции заявок"