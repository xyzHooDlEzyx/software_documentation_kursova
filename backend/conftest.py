import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _isolate_rate_limit_cache():
    """Throttle counters live in the cache; never let them leak between tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _force_login_covers_admin_session(monkeypatch):
    """force_login() in tests authenticates both the site and the admin UIs.

    Production keeps separate session cookies for admin paths
    (config.sessions.PathScopedSessionMiddleware); the test client only sets the
    default one, so mirror it under the admin cookie name. Separation itself is
    tested with real logins in accounts/tests/test_auth.py.
    """
    from django.conf import settings
    from django.test.client import ClientMixin

    original = ClientMixin._set_login_cookies

    def set_both(self, request):
        original(self, request)
        default = self.cookies[settings.SESSION_COOKIE_NAME]
        self.cookies[settings.ADMIN_SESSION_COOKIE_NAME] = default.value
        for attribute, value in default.items():
            self.cookies[settings.ADMIN_SESSION_COOKIE_NAME][attribute] = value

    monkeypatch.setattr(ClientMixin, "_set_login_cookies", set_both)
