"""عرض ثابت لملفات المواقع المدموجة (Fiers وغيرها) داخل مشروع دلال."""
import mimetypes
import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.template.loader import render_to_string

# CSS needed to render the unified Dalal navbar/footer on static pages.
CHROME_CSS = [
    'css/dalal-theme.css',
    'css/premium-ui.css',
    'css/modern-components.css',
    'css/enhanced-ui.css',
    'css/responsive.css',
    'css/enhanced-footer.css',
    'css/theme-switcher.css',
    'css/animations.css',
    'css/theme-tokens.css',
    'css/responsive-critical-fixes.css',
]
CHROME_HEAD_SNIPPET = (
    '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">\n'
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">\n'
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap" rel="stylesheet">\n'
    + '\n'.join(f'<link rel="stylesheet" href="/static/{p}">' for p in CHROME_CSS)
    + '\n<style>body{font-family:"Cairo",sans-serif}</style>'
)


def inject_dalal_chrome(html: str) -> str:
    """Inject unified Dalal header/footer into a static HTML page.

    Files on disk stay untouched — the chrome is added at serve time so
    every subsystem frontend shares templates/dalal/_*.html partials.
    """
    if 'dalal-chrome' in html:
        return html
    if re.search(r'</head>', html, re.I):
        html = re.sub(r'</head>', CHROME_HEAD_SNIPPET + '\n</head>', html, count=1, flags=re.I)
    body_match = re.search(r'<body[^>]*>', html, re.I)
    if body_match:
        pos = body_match.end()
        html = html[:pos] + '\n<div id="dalal-chrome-header"></div>' + html[pos:]
    if re.search(r'</body>', html, re.I):
        snippet = ('\n<div id="dalal-chrome-footer"></div>\n'
                   '<script src="/static/dalal-chrome/chrome.js" defer></script>\n</body>')
        html = re.sub(r'</body>', snippet, html, count=1, flags=re.I)
    return html


def chrome_part(request, part):
    """GET /chrome/<part>/ — serves the shared Dalal chrome fragments.

    Renders the real Django partials so {% url %}, site_settings and
    request.user resolve exactly like on properties pages.
    """
    parts = {
        'header': ('dalal/_navbar.html', 'text/html; charset=utf-8'),
        'footer': ('dalal/_footer.html', 'text/html; charset=utf-8'),
        'js': ('dalal/_chrome_js.html', 'application/javascript; charset=utf-8'),
    }
    if part not in parts:
        raise Http404('جزء غير موجود.')
    template, content_type = parts[part]
    html = render_to_string(template, request=request)
    if part == 'js':
        # strip the <script> wrapper — chrome.js evals the inner code
        html = re.sub(r'^\s*<script>\s*', '', html)
        html = re.sub(r'\s*</script>\s*$', '', html)
    return HttpResponse(html, content_type=content_type)


def _html_response(path: Path):
    """Serve an HTML file with Dalal chrome injected."""
    html = path.read_text(encoding='utf-8', errors='replace')
    return HttpResponse(inject_dalal_chrome(html), content_type='text/html; charset=utf-8')


def _root():
    return (Path(settings.BASE_DIR) / 'fiers_frontend').resolve()


def _erp_root():
    return (Path(settings.BASE_DIR) / 'erp_frontend').resolve()


def _flma_root():
    return (Path(settings.BASE_DIR) / 'flma_frontend').resolve()


def fiers_file(request, path=''):
    """يقدّم ملفات fiers_frontend بأمان — يمنع الخروج عن الجذر (../)."""
    root = _root()
    rel = path or 'index.html'
    target = (root / rel).resolve()
    if root != target and root not in target.parents:
        raise Http404('مسار خارج الجذر.')
    if target.is_dir():
        target = target / 'index.html'
    if not target.is_file():
        raise Http404('الملف غير موجود.')
    if target.suffix.lower() == '.html':
        return _html_response(target)
    content_type, _ = mimetypes.guess_type(target)
    return FileResponse(target.open('rb'),
                        content_type=content_type or 'application/octet-stream')


def flma_file(request, path=''):
    """يقدّم ملفات flma_frontend بأمان — يمنع الخروج عن الجذر (../)."""
    root = _flma_root()
    rel = path or 'index.html'
    target = (root / rel).resolve()
    if root != target and root not in target.parents:
        raise Http404('مسار خارج الجذر.')
    if target.is_dir():
        target = target / 'index.html'
    if not target.is_file():
        raise Http404('الملف غير موجود.')
    if target.suffix.lower() == '.html':
        return _html_response(target)
    content_type, _ = mimetypes.guess_type(target)
    return FileResponse(target.open('rb'),
                        content_type=content_type or 'application/octet-stream')


def erp_file(request, path=''):
    """يقدّم ملفات erp_frontend (TOX ERP) بأمان — يمنع الخروج عن الجذر (../)."""
    root = _erp_root()
    rel = path or 'index.html'
    target = (root / rel).resolve()
    if root != target and root not in target.parents:
        raise Http404('مسار خارج الجذر.')
    if target.is_dir():
        target = target / 'index.html'
    if not target.is_file():
        raise Http404('الملف غير موجود.')
    if target.suffix.lower() == '.html':
        return _html_response(target)
    content_type, _ = mimetypes.guess_type(target)
    return FileResponse(target.open('rb'),
                        content_type=content_type or 'application/octet-stream')
