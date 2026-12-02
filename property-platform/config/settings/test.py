import tempfile

from .base import *  # noqa: F401,F403

SECRET_KEY = "test-key"
DEBUG = False
ALLOWED_HOSTS = ["*"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
MEDIA_ROOT = tempfile.mkdtemp(prefix="property-media-")
ANTHROPIC_API_KEY = ""  # tests never call the network
