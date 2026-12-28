import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

call_command("migrate", interactive=False, verbosity=0)
call_command("seed_demo", verbosity=0)

application = get_wsgi_application()
