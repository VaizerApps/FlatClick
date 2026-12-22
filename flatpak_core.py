"""Validation and Flatpak command construction for FlatClick."""
import re
from urllib.parse import urlsplit, unquote

APP_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*){2,}")
REF = re.compile(r"app/([A-Za-z_][A-Za-z0-9_.-]*)/([A-Za-z0-9_-]+)/([A-Za-z0-9_.-]+)")
SCOPE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")


def flathub_id(value):
    from urllib.parse import urlsplit, unquote
    import re

    try:
        url = urlsplit(value.strip())

        if (url.scheme.lower() != "https"
                or url.hostname not in ("flathub.org", "www.flathub.org")
                or url.username is not None
                or url.password is not None
                or url.port is not None):
            return None

        parts = url.path.strip("/").split("/")

        if len(parts) == 3 and re.fullmatch(
                r"[A-Za-z]{2}(?:[-_][A-Za-z]{2})?", parts[0]):
            parts = parts[1:]

        if len(parts) != 2 or parts[0] != "apps":
            return None

        app_id = unquote(parts[1])
        return app_id if APP_ID.fullmatch(app_id) else None

    except ValueError:
        return None


def normalize_ref(ref):
    """Flatpak CLI may omit the app/ prefix from application refs."""
    if ref.startswith("app/"):
        return ref
    if ref.count("/") == 2:
        return "app/" + ref
    return ref


def valid_ref(ref):
    match = REF.fullmatch(normalize_ref(ref))
    return bool(match and APP_ID.fullmatch(match.group(1)))


def scope_option(scope):
    if scope == 'user':
        return '--user'
    if scope in ('system', 'default'):
        return '--system'
    if SCOPE.fullmatch(scope):
        return '--installation=' + scope
    raise ValueError('Érvénytelen telepítési hely')


def parse_list(text):
    rows = []
    for line in text.splitlines():
        fields = line.split('\t')
        if len(fields) != 4:
            continue
        name, ref, version, scope = (s.strip() for s in fields)
        ref = normalize_ref(ref)
        named = re.fullmatch(r"system \(([A-Za-z0-9_][A-Za-z0-9_.-]*)\)", scope)
        if named:
            scope = named.group(1)
        if valid_ref(ref) and SCOPE.fullmatch(scope):
            rows.append((name or ref.split('/')[1], ref, version, scope))
    return rows
