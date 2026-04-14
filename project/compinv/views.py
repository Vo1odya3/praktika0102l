from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from .forms import TehnikaForm
from .models import (
    Tehnika, Sotrudnik, Role, TehnikaType, Manufacturer,
    Status, Cabinet, Complekt, Request, RequestItem, Subdivision
)


def role_required(*role_names):
    def decorator(view_func):
        def wrap(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('compinv:login')
            try:
                employee = request.user.sotrudnik
                if employee.role.name in role_names:
                    return view_func(request, *args, **kwargs)
                else:
                    messages.error(request, 'Недостаточно прав для доступа')
                    return redirect('compinv:home')
            except Sotrudnik.DoesNotExist:
                messages.error(request, 'Профиль сотрудника не найден')
                return redirect('compinv:home')

        return wrap

    return decorator


def user_login(request):
    if request.user.is_authenticated:
        return redirect('compinv:home')

    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('compinv:home')
        else:
            messages.error(request, 'Неверный логин или пароль')

    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы')
    return redirect('compinv:login')


@login_required
def home(request):
    context = {
        'tehnika_count': Tehnika.objects.count(),
        'active_count': Tehnika.objects.filter(status__is_active=True).count(),
        'requests_new': Request.objects.filter(status='new').count() if hasattr(request.user,
                                                                                'sotrudnik') and request.user.sotrudnik.is_manager() else 0,
    }
    return render(request, 'tehnika/list.html', context)


@login_required
def tehnika_list(request):
    queryset = Tehnika.objects.select_related('type', 'manufacturer', 'status', 'cabinet', 'sotrudnik',
                                              'complekt').all()
    if hasattr(request.user, 'sotrudnik'):
        employee = request.user.sotrudnik
        if employee.role.name == 'Сотрудник':
            queryset = queryset.filter(Q(sotrudnik=employee) | Q(cabinet__subdivision=employee.subdivision))

    search_query = request.GET.get('search', '')
    if search_query:
        queryset = queryset.filter(
            Q(inventory_number__icontains=search_query) | Q(model_name__icontains=search_query) | Q(
                serial_number__icontains=search_query))

    type_id = request.GET.get('type')
    status_id = request.GET.get('status')
    cabinet_id = request.GET.get('cabinet')
    if type_id: queryset = queryset.filter(type_id=type_id)
    if status_id: queryset = queryset.filter(status_id=status_id)
    if cabinet_id: queryset = queryset.filter(cabinet_id=cabinet_id)

    context = {
        'tehnika_list': queryset, 'search_query': search_query,
        'types': TehnikaType.objects.all(), 'statuses': Status.objects.all(), 'cabinets': Cabinet.objects.all(),
        'current_type': type_id, 'current_status': status_id, 'current_cabinet': cabinet_id,
    }
    return render(request, 'tehnika/list.html', context)


@login_required
def tehnika_detail(request, pk):
    tehnika = get_object_or_404(
        Tehnika.objects.select_related('type', 'manufacturer', 'status', 'cabinet', 'sotrudnik', 'complekt'), pk=pk)
    if hasattr(request.user, 'sotrudnik'):
        employee = request.user.sotrudnik
        if employee.role.name == 'Сотрудник' and tehnika.sotrudnik != employee:
            messages.error(request, 'Доступ запрещён')
            return redirect('compinv:tehnika_list')

    context = {
        'tehnika': tehnika,
        'can_edit': hasattr(request.user, 'sotrudnik') and request.user.sotrudnik.role.name == 'Админ'
    }
    return render(request, 'tehnika/detail.html', context)


@login_required
@role_required('Админ')
def tehnika_create(request):
    if request.method == 'POST':
        form = TehnikaForm(request.POST)
        if form.is_valid():
            t = form.save()
            messages.success(request, f'Техника "{t.inventory_number}" добавлена')
            return redirect('compinv:tehnika_detail', pk=t.pk)
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = TehnikaForm()
    return render(request, 'tehnika/form.html', {'form': form, 'title': 'Добавить технику'})


@login_required
@role_required('Админ')
def tehnika_edit(request, pk):
    t = get_object_or_404(Tehnika, pk=pk)
    if request.method == 'POST':
        form = TehnikaForm(request.POST, instance=t)
        if form.is_valid():
            form.save()
            messages.success(request, 'Изменения сохранены')
            return redirect('compinv:tehnika_detail', pk=t.pk)
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = TehnikaForm(instance=t)
    return render(request, 'tehnika/form.html', {'form': form, 'title': 'Редактировать технику', 'tehnika': t})


@login_required
@role_required('Админ')
def tehnika_delete(request, pk):
    t = get_object_or_404(Tehnika, pk=pk)
    if request.method == 'POST':
        inv = t.inventory_number
        t.delete()
        messages.success(request, f'Техника {inv} удалена')
        return redirect('compinv:tehnika_list')
    return render(request, 'tehnika/confirm_delete.html', {'tehnika': t})


@login_required
@role_required('Сотрудник')
def request_create(request):
    employee = request.user.sotrudnik
    if request.method == 'POST':
        description = request.POST.get('description', '')
        if not description:
            messages.error(request, 'Опишите причину запроса')
            return render(request, 'request/form.html', {'title': 'Новая заявка',
                                                         'available_tehnika': Tehnika.objects.filter(
                                                             status__name='В резерве')})

        new_req = Request.objects.create(employee=employee, description=description, status='new')
        for tk_id in request.POST.getlist('tehnika_items'):
            if tk_id:
                try:
                    RequestItem.objects.create(request=new_req, tehnika_id=tk_id)
                except:
                    pass
        for item_text in request.POST.getlist('custom_item'):
            if item_text.strip(): RequestItem.objects.create(request=new_req, description=item_text.strip())

        messages.success(request, 'Заявка создана')
        return redirect('compinv:request_list_employee')

    return render(request, 'request/form.html',
                  {'title': 'Новая заявка', 'available_tehnika': Tehnika.objects.filter(status__name='В резерве')})


@login_required
@role_required('Сотрудник')
def request_list_employee(request):
    requests = Request.objects.filter(employee=request.user.sotrudnik).order_by('-created_at')
    return render(request, 'request/employee_list.html', {'requests': requests})


@login_required
@role_required('Менеджер', 'Админ')
def request_list_manager(request):
    status_filter = request.GET.get('status', '')
    qs = Request.objects.select_related('employee', 'employee__subdivision').order_by('-created_at')
    if status_filter: qs = qs.filter(status=status_filter)
    return render(request, 'request/manager_list.html',
                  {'requests': qs, 'status_choices': Request.ReqStatus.choices, 'current_status': status_filter})


@login_required
@role_required('Менеджер', 'Админ')
def request_process(request, pk, action):
    req = get_object_or_404(Request, pk=pk)
    if action == 'approve':
        req.status = Request.ReqStatus.APPROVED
        req.manager_comment = request.POST.get('manager_comment', '')
        for item in req.items.filter(tehnika__isnull=False):
            if item.tehnika.status.name == 'В резерве':
                item.tehnika.status = Status.objects.get(name='В эксплуатации')
                item.tehnika.sotrudnik = req.employee
                item.tehnika.save()
        messages.success(request, f'Заявка #{req.id} принята')
    elif action == 'reject':
        req.status = Request.ReqStatus.REJECTED
        req.manager_comment = request.POST.get('manager_comment', '')
        messages.info(request, f'Заявка #{req.id} отклонена')
    req.save()
    return redirect('compinv:request_list_manager')


# === СПРАВОЧНИКИ ===
@login_required
@role_required('Админ')
def admin_dashboard(request):
    return render(request, 'admin/dashboard.html', {
        'roles_count': Role.objects.count(), 'types_count': TehnikaType.objects.count(),
        'manufacturers_count': Manufacturer.objects.count(), 'statuses_count': Status.objects.count(),
        'subdivisions_count': Subdivision.objects.count(), 'cabinets_count': Cabinet.objects.count(),
        'komplekts_count': Complekt.objects.count(), 'sotrudniki_count': Sotrudnik.objects.count(),
    })


@login_required
@role_required('Админ')
def role_list(request): return render(request, 'admin/role/list.html', {'roles': Role.objects.all(), 'title': 'Роли'})


@login_required
@role_required('Админ')
def role_create(request):
    if request.method == 'POST':
        n = request.POST.get('name', '')
        if n: Role.objects.create(name=n); messages.success(request, 'Добавлено'); return redirect('compinv:role_list')
    return render(request, 'admin/role/form.html', {'title': 'Добавить роль'})


@login_required
@role_required('Админ')
def role_edit(request, pk):
    obj = get_object_or_404(Role, pk=pk)
    if request.method == 'POST': obj.name = request.POST.get('name', ''); obj.save(); messages.success(request,
                                                                                                       'Обновлено'); return redirect(
        'compinv:role_list')
    return render(request, 'admin/role/form.html', {'title': 'Редактировать роль', 'role': obj})


@login_required
@role_required('Админ')
def role_delete(request, pk):
    obj = get_object_or_404(Role, pk=pk)
    if request.method == 'POST': obj.delete(); messages.success(request, 'Удалено'); return redirect(
        'compinv:role_list')
    return render(request, 'admin/role/confirm_delete.html', {'role': obj})


@login_required
@role_required('Админ')
def tehnika_type_list(request): return render(request, 'admin/tehnika_type/list.html',
                                              {'types': TehnikaType.objects.all(), 'title': 'Типы техники'})


@login_required
@role_required('Админ')
def tehnika_type_create(request):
    if request.method == 'POST':
        n = request.POST.get('name', '')
        if n: TehnikaType.objects.create(name=n); messages.success(request, 'Добавлено'); return redirect(
            'compinv:tehnika_type_list')
    return render(request, 'admin/tehnika_type/form.html', {'title': 'Добавить тип'})


@login_required
@role_required('Админ')
def tehnika_type_edit(request, pk):
    obj = get_object_or_404(TehnikaType, pk=pk)
    if request.method == 'POST': obj.name = request.POST.get('name', ''); obj.save(); messages.success(request,
                                                                                                       'Обновлено'); return redirect(
        'compinv:tehnika_type_list')
    return render(request, 'admin/tehnika_type/form.html', {'title': 'Редактировать тип', 'type': obj})


@login_required
@role_required('Админ')
def tehnika_type_delete(request, pk):
    obj = get_object_or_404(TehnikaType, pk=pk)
    if request.method == 'POST': obj.delete(); messages.success(request, 'Удалено'); return redirect(
        'compinv:tehnika_type_list')
    return render(request, 'admin/tehnika_type/confirm_delete.html', {'type': obj})


@login_required
@role_required('Админ')
def manufacturer_list(request): return render(request, 'admin/manufacturer/list.html',
                                              {'manufacturers': Manufacturer.objects.all(), 'title': 'Производители'})


@login_required
@role_required('Админ')
def manufacturer_create(request):
    if request.method == 'POST':
        n = request.POST.get('name', '')
        if n: Manufacturer.objects.create(name=n); messages.success(request, 'Добавлено'); return redirect(
            'compinv:manufacturer_list')
    return render(request, 'admin/manufacturer/form.html', {'title': 'Добавить производителя'})


@login_required
@role_required('Админ')
def manufacturer_edit(request, pk):
    obj = get_object_or_404(Manufacturer, pk=pk)
    if request.method == 'POST': obj.name = request.POST.get('name', ''); obj.save(); messages.success(request,
                                                                                                       'Обновлено'); return redirect(
        'compinv:manufacturer_list')
    return render(request, 'admin/manufacturer/form.html',
                  {'title': 'Редактировать производителя', 'manufacturer': obj})


@login_required
@role_required('Админ')
def manufacturer_delete(request, pk):
    obj = get_object_or_404(Manufacturer, pk=pk)
    if request.method == 'POST': obj.delete(); messages.success(request, 'Удалено'); return redirect(
        'compinv:manufacturer_list')
    return render(request, 'admin/manufacturer/confirm_delete.html', {'manufacturer': obj})


@login_required
@role_required('Админ')
def status_list(request): return render(request, 'admin/status/list.html',
                                        {'statuses': Status.objects.all(), 'title': 'Статусы'})


@login_required
@role_required('Админ')
def status_create(request):
    if request.method == 'POST':
        n, ia = request.POST.get('name', ''), bool(request.POST.get('is_active'))
        if n: Status.objects.create(name=n, is_active=ia); messages.success(request, 'Добавлено'); return redirect(
            'compinv:status_list')
    return render(request, 'admin/status/form.html', {'title': 'Добавить статус'})


@login_required
@role_required('Админ')
def status_edit(request, pk):
    obj = get_object_or_404(Status, pk=pk)
    if request.method == 'POST': obj.name = request.POST.get('name', ''); obj.is_active = bool(
        request.POST.get('is_active')); obj.save(); messages.success(request, 'Обновлено'); return redirect(
        'compinv:status_list')
    return render(request, 'admin/status/form.html', {'title': 'Редактировать статус', 'status': obj})


@login_required
@role_required('Админ')
def status_delete(request, pk):
    obj = get_object_or_404(Status, pk=pk)
    if request.method == 'POST': obj.delete(); messages.success(request, 'Удалено'); return redirect(
        'compinv:status_list')
    return render(request, 'admin/status/confirm_delete.html', {'status': obj})


@login_required
@role_required('Админ')
def subdivision_list(request): return render(request, 'admin/subdivision/list.html',
                                             {'subdivisions': Subdivision.objects.all(), 'title': 'Подразделения'})


@login_required
@role_required('Админ')
def subdivision_create(request):
    if request.method == 'POST':
        n = request.POST.get('name', '')
        if n: Subdivision.objects.create(name=n); messages.success(request, 'Добавлено'); return redirect(
            'compinv:subdivision_list')
    return render(request, 'admin/subdivision/form.html', {'title': 'Добавить подразделение'})


@login_required
@role_required('Админ')
def subdivision_edit(request, pk):
    obj = get_object_or_404(Subdivision, pk=pk)
    if request.method == 'POST': obj.name = request.POST.get('name', ''); obj.save(); messages.success(request,
                                                                                                       'Обновлено'); return redirect(
        'compinv:subdivision_list')
    return render(request, 'admin/subdivision/form.html', {'title': 'Редактировать подразделение', 'subdivision': obj})


@login_required
@role_required('Админ')
def subdivision_delete(request, pk):
    obj = get_object_or_404(Subdivision, pk=pk)
    if request.method == 'POST': obj.delete(); messages.success(request, 'Удалено'); return redirect(
        'compinv:subdivision_list')
    return render(request, 'admin/subdivision/confirm_delete.html', {'subdivision': obj})


@login_required
@role_required('Админ')
def cabinet_list(request): return render(request, 'admin/cabinet/list.html',
                                         {'cabinets': Cabinet.objects.select_related('subdivision').all(),
                                          'title': 'Кабинеты', 'subdivisions': Subdivision.objects.all()})


@login_required
@role_required('Админ')
def cabinet_create(request):
    if request.method == 'POST':
        n, sid = request.POST.get('name'), request.POST.get('subdivision')
        if n and sid: Cabinet.objects.create(name=n, subdivision_id=sid); messages.success(request,
                                                                                           'Добавлен'); return redirect(
            'compinv:cabinet_list')
    return render(request, 'admin/cabinet/form.html',
                  {'title': 'Добавить кабинет', 'subdivisions': Subdivision.objects.all()})


@login_required
@role_required('Админ')
def cabinet_edit(request, pk):
    c = get_object_or_404(Cabinet, pk=pk)
    if request.method == 'POST': c.name = request.POST.get('name'); c.subdivision_id = request.POST.get(
        'subdivision'); c.save(); messages.success(request, 'Обновлён'); return redirect('compinv:cabinet_list')
    return render(request, 'admin/cabinet/form.html',
                  {'title': 'Редактировать кабинет', 'cabinet': c, 'subdivisions': Subdivision.objects.all()})


@login_required
@role_required('Админ')
def cabinet_delete(request, pk):
    c = get_object_or_404(Cabinet, pk=pk)
    if request.method == 'POST': c.delete(); messages.success(request, 'Удалён'); return redirect(
        'compinv:cabinet_list')
    return render(request, 'admin/cabinet/confirm_delete.html', {'cabinet': c})


@login_required
@role_required('Админ')
def complekt_list(request): return render(request, 'admin/complekt/list.html',
                                          {'komplekts': Complekt.objects.select_related('cabinet').all(),
                                           'title': 'Комплекты', 'cabinets': Cabinet.objects.all()})


@login_required
@role_required('Админ')
def complekt_create(request):
    if request.method == 'POST':
        n, cid = request.POST.get('name'), request.POST.get('cabinet')
        if n and cid: Complekt.objects.create(name=n, cabinet_id=cid); messages.success(request,
                                                                                        'Добавлен'); return redirect(
            'compinv:complekt_list')
    return render(request, 'admin/complekt/form.html',
                  {'title': 'Добавить комплект', 'cabinets': Cabinet.objects.all()})


@login_required
@role_required('Админ')
def complekt_edit(request, pk):
    k = get_object_or_404(Complekt, pk=pk)
    if request.method == 'POST': k.name = request.POST.get('name'); k.cabinet_id = request.POST.get(
        'cabinet'); k.save(); messages.success(request, 'Обновлён'); return redirect('compinv:complekt_list')
    return render(request, 'admin/complekt/form.html',
                  {'title': 'Редактировать комплект', 'komplekt': k, 'cabinets': Cabinet.objects.all()})


@login_required
@role_required('Админ')
def complekt_delete(request, pk):
    k = get_object_or_404(Complekt, pk=pk)
    if request.method == 'POST': k.delete(); messages.success(request, 'Удалён'); return redirect(
        'compinv:complekt_list')
    return render(request, 'admin/complekt/confirm_delete.html', {'komplekt': k})


@login_required
@role_required('Админ')
def sotrudnik_list(request): return render(request, 'admin/sotrudnik/list.html', {
    'sotrudniki': Sotrudnik.objects.select_related('role', 'subdivision', 'user').all(), 'title': 'Сотрудники',
    'roles': Role.objects.all(), 'subdivisions': Subdivision.objects.all(), 'users': User.objects.all()})


@login_required
@role_required('Админ')
def sotrudnik_create(request):
    if request.method == 'POST':
        fn, jt, sub_id, r_id, u_id = request.POST.get('full_name'), request.POST.get('job_title'), request.POST.get(
            'subdivision') or None, request.POST.get('role'), request.POST.get('user') or None
        if fn and r_id: Sotrudnik.objects.create(full_name=fn, job_title=jt, subdivision_id=sub_id, role_id=r_id,
                                                 user_id=u_id); messages.success(request, 'Добавлен'); return redirect(
            'compinv:sotrudnik_list')
    return render(request, 'admin/sotrudnik/form.html', {'title': 'Добавить сотрудника', 'roles': Role.objects.all(),
                                                         'subdivisions': Subdivision.objects.all(),
                                                         'users': User.objects.all()})


@login_required
@role_required('Админ')
def sotrudnik_edit(request, pk):
    s = get_object_or_404(Sotrudnik, pk=pk)
    if request.method == 'POST':
        s.full_name = request.POST.get('full_name');
        s.job_title = request.POST.get('job_title');
        s.subdivision_id = request.POST.get('subdivision') or None;
        s.role_id = request.POST.get('role');
        s.user_id = request.POST.get('user') or None;
        s.save()
        messages.success(request, 'Обновлён');
        return redirect('compinv:sotrudnik_list')
    return render(request, 'admin/sotrudnik/form.html',
                  {'title': 'Редактировать сотрудника', 'sotrudnik': s, 'roles': Role.objects.all(),
                   'subdivisions': Subdivision.objects.all(), 'users': User.objects.all()})


@login_required
@role_required('Админ')
def sotrudnik_delete(request, pk):
    s = get_object_or_404(Sotrudnik, pk=pk)
    if request.method == 'POST': s.delete(); messages.success(request, 'Удалён'); return redirect(
        'compinv:sotrudnik_list')
    return render(request, 'admin/sotrudnik/confirm_delete.html', {'sotrudnik': s})