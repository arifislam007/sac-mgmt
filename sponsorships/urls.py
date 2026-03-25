from django.urls import path

from . import views

urlpatterns = [
    path('', views.sponsorship_list, name='sponsorship_list'),
    path('create/', views.sponsorship_create, name='sponsorship_create'),
    path('bulk/', views.bulk_sponsorship, name='bulk_sponsorship'),
    path('history/', views.sponsorship_history, name='sponsorship_history'),
    path('<int:sponsorship_id>/unlink/', views.sponsorship_unlink, name='sponsorship_unlink'),
]
