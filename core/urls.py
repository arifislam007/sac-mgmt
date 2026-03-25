from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('accounting/', views.accounting_index, name='accounting_index'),
    path('accounting/ledger/', views.accounting_ledger, name='accounting_ledger'),
    path('accounting/ledger/report/', views.accounting_ledger_report, name='accounting_ledger_report'),
    path('accounting/receipt/<int:sponsorship_id>/', views.money_receipt, name='money_receipt'),
    path('accounting/receipt/<int:sponsorship_id>/send-email/', views.send_money_receipt_email, name='send_money_receipt_email'),
    path('accounting/acknowledgement/<int:sponsorship_id>/', views.acknowledgement_letter, name='acknowledgement_letter'),
    path('accounting/acknowledgement/<int:sponsorship_id>/send-email/', views.send_acknowledgement_email, name='send_acknowledgement_email'),
    path('accounting/statement/', views.donor_statement, name='donor_statement'),
    path('export/', views.export_data, name='export_data'),
]
