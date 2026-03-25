from django.urls import path

from . import views

urlpatterns = [
    path('', views.donor_list, name='donor_list'),
    path('add/', views.donor_create, name='donor_add'),
    path('<int:donor_id>/', views.donor_detail, name='donor_detail'),
    path('<int:donor_id>/edit/', views.donor_edit, name='donor_edit'),
]
