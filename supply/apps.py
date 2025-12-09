from django.apps import AppConfig


class SupplyConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'msrrms.supply'
    label = 'supply'  # Ensures Django recognizes models correctly
