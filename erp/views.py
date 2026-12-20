from django.conf import settings
from django.http import FileResponse, Http404


def _frontend_root():
    return getattr(settings, "ERP_FRONTEND_ROOT", settings.BASE_DIR / "erp_frontend")


def frontend_page(request, page):
    root = _frontend_root()
    target = root / page if page == "index.html" else root / "pages" / page
    if not target.exists() or target.suffix != ".html":
        raise Http404("Page not found")
    response = FileResponse(target.open("rb"), content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


def favicon(request):
    target = _frontend_root() / "assets" / "img" / "tox-sales-mark.svg"
    if not target.exists():
        raise Http404("Favicon not found")
    return FileResponse(target.open("rb"), content_type="image/svg+xml")
