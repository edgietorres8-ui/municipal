"""
ASGI config for msrrms project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""

import os
import sys
from pathlib import Path

# Add both the project root and the nested msrrms directory to Python path
# This allows Django to find the supply app at msrrms/supply
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MSRRMS_DIR = PROJECT_ROOT / "msrrms"
sys.path.insert(0, str(MSRRMS_DIR))
sys.path.insert(0, str(PROJECT_ROOT))

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'msrrms.settings')

application = get_asgi_application()
