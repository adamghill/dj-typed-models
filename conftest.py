from django.conf import settings


def pytest_configure():
    installed_apps = [
        "django.contrib.sessions",
        "django.contrib.messages",
    ]

    settings.configure(
        SECRET_KEY="this-is-a-secret",  # noqa: S106 - only used by tests
        MIDDLEWARE=[
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
        ],
        INSTALLED_APPS=installed_apps,
        UNIT_TEST=True,
    )
