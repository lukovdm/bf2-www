# Ensure that Django uses consistent datetime parsing across languages: use the
# input formats from the settings, so 01/02/2001 is 1 February in English too.
from django.conf import settings

DATE_INPUT_FORMATS = settings.DATE_INPUT_FORMATS
DATETIME_INPUT_FORMATS = settings.DATETIME_INPUT_FORMATS
