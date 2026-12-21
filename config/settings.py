import os
from pathlib import Path

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
DEMONSTRACAO = os.getenv("DEMONSTRACAO") == "1"
DOMINIO_EMAIL = os.environ["DOMINIO_EMAIL"].strip().lower()
manha, tarde = int(os.environ["FIM_MANHA"]), int(os.environ["FIM_TARDE"])
if not (7 < manha < tarde < 22 and DOMINIO_EMAIL and os.environ["MYSQL_PASSWORD"]):
    raise ImproperlyConfigured("Confira domínio, turnos e senha MySQL no .env")
TURNOS = {"manha": ("Manhã", 7, manha), "tarde": ("Tarde", manha, tarde),
          "noite": ("Noite", tarde, 22)}
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
    "django.contrib.messages", "django.contrib.staticfiles",
    "usuarios", "laboratorios", "reservas", "dashboard", "notificacoes.apps.NotificacoesConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.mysql", "HOST": "127.0.0.1",
    "PORT": os.environ["MYSQL_PORT"], "NAME": os.environ["MYSQL_DATABASE"],
    "USER": os.environ["MYSQL_USER"], "PASSWORD": os.environ["MYSQL_PASSWORD"],
    "OPTIONS": {"charset": "utf8mb4", "connect_timeout": 5,
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES', default_storage_engine=InnoDB"},
    "TEST": {"CHARSET": "utf8mb4"},
}}
AUTH_USER_MODEL = "usuarios.Usuario"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + nome}
    for nome in ("UserAttributeSimilarityValidator", "MinimumLengthValidator",
                 "CommonPasswordValidator", "NumericPasswordValidator")
]
LOGIN_URL = "acesso"
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Fortaleza"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
