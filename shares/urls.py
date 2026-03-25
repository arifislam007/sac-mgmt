from django.urls import path

from . import views

urlpatterns = [
    path('share/success/', views.share_success, name='share_success'),
    path('share/<str:token>/', views.public_share, name='public_share'),
    path('share/<str:token>/interest/', views.public_share, name='public_share_interest'),
    path('students/<int:student_id>/generate-link/', views.generate_share_link, name='generate_share_link'),
    path('interests/', views.interest_list, name='interest_list'),
    path('interests/<int:interest_id>/', views.interest_detail, name='interest_detail'),
]
