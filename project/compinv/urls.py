from django.urls import path
from . import views

app_name = 'compinv'

urlpatterns = [
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('tehnika/', views.tehnika_list, name='home'),

    path('tehnika/', views.tehnika_list, name='tehnika_list'),
    path('tehnika/<int:pk>/', views.tehnika_detail, name='tehnika_detail'),
    path('tehnika/create/', views.tehnika_create, name='tehnika_create'),
    path('tehnika/<int:pk>/edit/', views.tehnika_edit, name='tehnika_edit'),
    path('tehnika/<int:pk>/delete/', views.tehnika_delete, name='tehnika_delete'),

    path('request/create/', views.request_create, name='request_create'),
    path('my-requests/', views.request_list_employee, name='request_list_employee'),
    path('manager/requests/', views.request_list_manager, name='request_list_manager'),
    path('manager/request/<int:pk>/<str:action>/', views.request_process, name='request_process'),

    path('panel/', views.admin_dashboard, name='admin_dashboard'),
    path('panel/roles/', views.role_list, name='role_list'),
    path('panel/roles/create/', views.role_create, name='role_create'),
    path('panel/roles/<int:pk>/edit/', views.role_edit, name='role_edit'),
    path('panel/roles/<int:pk>/delete/', views.role_delete, name='role_delete'),

    path('panel/types/', views.tehnika_type_list, name='tehnika_type_list'),
    path('panel/types/create/', views.tehnika_type_create, name='tehnika_type_create'),
    path('panel/types/<int:pk>/edit/', views.tehnika_type_edit, name='tehnika_type_edit'),
    path('panel/types/<int:pk>/delete/', views.tehnika_type_delete, name='tehnika_type_delete'),

    path('panel/manufacturers/', views.manufacturer_list, name='manufacturer_list'),
    path('panel/manufacturers/create/', views.manufacturer_create, name='manufacturer_create'),
    path('panel/manufacturers/<int:pk>/edit/', views.manufacturer_edit, name='manufacturer_edit'),
    path('panel/manufacturers/<int:pk>/delete/', views.manufacturer_delete, name='manufacturer_delete'),

    path('panel/statuses/', views.status_list, name='status_list'),
    path('panel/statuses/create/', views.status_create, name='status_create'),
    path('panel/statuses/<int:pk>/edit/', views.status_edit, name='status_edit'),
    path('panel/statuses/<int:pk>/delete/', views.status_delete, name='status_delete'),

    path('panel/subdivisions/', views.subdivision_list, name='subdivision_list'),
    path('panel/subdivisions/create/', views.subdivision_create, name='subdivision_create'),
    path('panel/subdivisions/<int:pk>/edit/', views.subdivision_edit, name='subdivision_edit'),
    path('panel/subdivisions/<int:pk>/delete/', views.subdivision_delete, name='subdivision_delete'),

    path('panel/cabinets/', views.cabinet_list, name='cabinet_list'),
    path('panel/cabinets/create/', views.cabinet_create, name='cabinet_create'),
    path('panel/cabinets/<int:pk>/edit/', views.cabinet_edit, name='cabinet_edit'),
    path('panel/cabinets/<int:pk>/delete/', views.cabinet_delete, name='cabinet_delete'),

    path('panel/komplekts/', views.complekt_list, name='complekt_list'),
    path('panel/komplekts/create/', views.complekt_create, name='complekt_create'),
    path('panel/komplekts/<int:pk>/edit/', views.complekt_edit, name='complekt_edit'),
    path('panel/komplekts/<int:pk>/delete/', views.complekt_delete, name='complekt_delete'),

    path('panel/sotrudniki/', views.sotrudnik_list, name='sotrudnik_list'),
    path('panel/sotrudniki/create/', views.sotrudnik_create, name='sotrudnik_create'),
    path('panel/sotrudniki/<int:pk>/edit/', views.sotrudnik_edit, name='sotrudnik_edit'),
    path('panel/sotrudniki/<int:pk>/delete/', views.sotrudnik_delete, name='sotrudnik_delete'),
]