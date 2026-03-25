from django.db.models.signals import post_save
from django.dispatch import receiver

from sponsorships.models import Sponsorship

from .models import LedgerEntry


@receiver(post_save, sender=Sponsorship)
def sync_sponsorship_to_ledger(sender, instance, **kwargs):
    """Auto-post sponsorship donations to ledger as credit entries."""
    defaults = {
        'entry_date': instance.sponsorship_date,
        'reference_id': f'RCPT-{instance.id:06d}',
        'particulars': f'Sponsorship donation from {instance.donor.name} for {instance.student.name}',
        'category': LedgerEntry.CATEGORY_DONATION,
        'entry_type': LedgerEntry.TYPE_CREDIT,
        'amount': instance.amount,
        'payment_method': LedgerEntry.METHOD_BANK,
    }

    ledger_entry, created = LedgerEntry.objects.get_or_create(
        sponsorship=instance,
        defaults=defaults,
    )

    if not created:
        updated_fields = []
        for field, value in defaults.items():
            if getattr(ledger_entry, field) != value:
                setattr(ledger_entry, field, value)
                updated_fields.append(field)

        if updated_fields:
            updated_fields.append('updated_at')
            ledger_entry.save(update_fields=updated_fields)

    if not ledger_entry.voucher_no:
        ledger_entry.voucher_no = f'LED-{ledger_entry.entry_date.strftime("%Y%m%d")}-{ledger_entry.id:05d}'
        ledger_entry.save(update_fields=['voucher_no', 'updated_at'])
