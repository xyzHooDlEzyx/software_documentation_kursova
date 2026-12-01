from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware

ADMIN_PATH_PREFIXES = ("/admin/", "/django-admin/")


def session_cookie_name(request) -> str:
    """Admin UIs and the React site use separate session cookies.

    Browsers share cookies between ports of one host (localhost:8000 and
    localhost:5173), so with a single cookie a login in the admin would also log
    the same account into the site, and a logout in one would end both.
    """
    if request.path.startswith(ADMIN_PATH_PREFIXES):
        return settings.ADMIN_SESSION_COOKIE_NAME
    return settings.SESSION_COOKIE_NAME


class PathScopedSessionMiddleware(SessionMiddleware):
    """Django's SessionMiddleware with a separate cookie for admin paths."""

    def process_request(self, request):
        session_key = request.COOKIES.get(session_cookie_name(request))
        request.session = self.SessionStore(session_key)

    def process_response(self, request, response):
        cookie_name = session_cookie_name(request)
        default_name = settings.SESSION_COOKIE_NAME
        if cookie_name == default_name:
            return super().process_response(request, response)

        # Let Django's implementation work on the admin cookie as if it were the
        # default one, then rename the cookie it set or deleted.
        original_cookies = request.COOKIES
        request.COOKIES = {
            name: value
            for name, value in original_cookies.items()
            if name != default_name
        }
        if cookie_name in original_cookies:
            request.COOKIES[default_name] = original_cookies[cookie_name]
        try:
            response = super().process_response(request, response)
        finally:
            request.COOKIES = original_cookies
        morsel = response.cookies.pop(default_name, None)
        if morsel is not None:
            response.cookies[cookie_name] = morsel.value
            for attribute, value in morsel.items():
                response.cookies[cookie_name][attribute] = value
        return response
