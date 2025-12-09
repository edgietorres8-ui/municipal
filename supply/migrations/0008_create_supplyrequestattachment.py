# Generated migration to create SupplyRequestAttachment

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('supply', '0007_poattachment'),
    ]

    operations = [
        # Create the new SupplyRequestAttachment table
        migrations.CreateModel(
            name='SupplyRequestAttachment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('attachment_type', models.CharField(choices=[('PO', 'Purchase Order'), ('QUOTATION', 'Quotation'), ('INVOICE', 'Invoice'), ('DELIVERY_NOTE', 'Delivery Note'), ('OTHER', 'Other Document')], default='PO', max_length=20)),
                ('file', models.FileField(upload_to='supply_request_attachments/%Y/%m/%d/')),
                ('original_filename', models.CharField(max_length=255)),
                ('file_size', models.IntegerField(help_text='File size in bytes')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('description', models.TextField(blank=True, help_text='Optional description of the attachment')),
                ('request', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='supply.supplyrequest')),
                ('uploaded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Supply Request Attachment',
                'verbose_name_plural': 'Supply Request Attachments',
                'ordering': ['-uploaded_at'],
            },
        ),
        migrations.AddIndex(
            model_name='supplyrequestattachment',
            index=models.Index(fields=['request', 'attachment_type'], name='supply_supp_request_26a8c1_idx'),
        ),
        migrations.AddIndex(
            model_name='supplyrequestattachment',
            index=models.Index(fields=['uploaded_at'], name='supply_supp_uploade_a1b2c3_idx'),
        ),
    ]
