# Generated manually to remove Release model

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('supply', '0004_auditlog'),
    ]

    operations = [
        migrations.RunSQL(
            "DROP TABLE IF EXISTS supply_release;",
            reverse_sql="-- Cannot reverse this migration"
        ),
    ]
