from django.conf import settings


def pytest_configure():
    settings.configure(
        SECRET_KEY="this-is-a-secret",  # noqa: S106 - only used by tests
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
        DEFAULT_AUTO_FIELD="django.db.models.BigAutoField",
        INSTALLED_APPS=[
            "django.contrib.contenttypes",
            "django.contrib.auth",
            "tests.shop",
            "tests.readme_app",
        ],
        USE_TZ=True,
    )
