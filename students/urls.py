from django.urls import path

from . import views

urlpatterns = [
    path('', views.student_list, name='student_list'),
    path('add/', views.student_create, name='student_add'),
    path('bulk-upload/', views.student_bulk_upload, name='student_bulk_upload'),
    path('<int:student_id>/', views.student_detail, name='student_detail'),
    path('<int:student_id>/edit/', views.student_edit, name='student_edit'),
    path('<int:student_id>/sponsor/', views.sponsor_child, name='sponsor_child'),
]
