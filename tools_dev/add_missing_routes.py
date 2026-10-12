"""Add urls.py routes for template {% url %} names whose view exists but has no route.

Every entry below is (url name, module, attribute, path). The tool verifies that the
name and the path string are both unused by active patterns and that the referenced
attribute exists on the module, then inserts the block before the closing bracket of
urlpatterns. Run without --apply to review.
"""
import argparse, ast, importlib, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
django.setup()

D = "dallal_views"
S = "super_admin_views"

ROUTES = [
    # Dallal travel / hotel / resort pages
    ("broker_hotels", D, "broker_hotels", "dashboard/broker/hotels/"),
    ("broker_hotels_outside", D, "broker_hotels_outside", "dashboard/broker/hotels-outside/"),
    ("broker_resorts", D, "broker_resorts", "dashboard/broker/resorts/"),
    ("broker_resorts_outside", D, "broker_resorts_outside", "dashboard/broker/resorts-outside/"),
    ("dallal_hotel_create", D, "dallal_hotel_create", "dashboard/dallal/hotels/create/"),
    ("dallal_hotel_edit", D, "dallal_hotel_edit", "dashboard/dallal/hotels/<int:hotel_id>/edit/"),
    ("dallal_hotel_outside_create", D, "dallal_hotel_outside_create", "dashboard/dallal/hotels-outside/create/"),
    ("dallal_hotel_outside_edit", D, "dallal_hotel_outside_edit", "dashboard/dallal/hotels-outside/<int:hotel_id>/edit/"),
    ("dallal_hotel_outside_delete", D, "dallal_hotel_outside_delete", "dashboard/dallal/hotels-outside/<int:hotel_id>/delete/"),
    ("dallal_resort_create", D, "dallal_resort_create", "dashboard/dallal/resorts/create/"),
    ("dallal_resort_edit", D, "dallal_resort_edit", "dashboard/dallal/resorts/<int:resort_id>/edit/"),
    ("dallal_resort_delete", D, "dallal_resort_delete", "dashboard/dallal/resorts/<int:resort_id>/delete/"),
    ("dallal_resort_outside_create", D, "dallal_resort_outside_create", "dashboard/dallal/resorts-outside/create/"),
    ("dallal_resort_outside_edit", D, "dallal_resort_outside_edit", "dashboard/dallal/resorts-outside/<int:resort_id>/edit/"),
    ("dallal_resort_outside_delete", D, "dallal_resort_outside_delete", "dashboard/dallal/resorts-outside/<int:resort_id>/delete/"),
    ("dallal_travel_company_delete", D, "dallal_travel_company_delete", "dashboard/dallal/travel-companies/<int:company_id>/delete/"),
    ("hotel_outside_post_create", D, "hotel_outside_post_create", "dashboard/dallal/hotels-outside/<int:hotel_id>/posts/create/"),
    ("resort_post_create", D, "resort_post_create", "dashboard/dallal/resorts/<int:resort_id>/posts/create/"),
    ("resort_outside_post_create", D, "resort_outside_post_create", "dashboard/dallal/resorts-outside/<int:resort_id>/posts/create/"),
    ("travel_company_post_create", D, "travel_company_post_create", "travel-companies/<int:company_id>/posts/create/"),
    ("travel_company_post_edit", D, "travel_company_post_edit", "travel-companies/<int:company_id>/posts/<int:post_id>/edit/"),
    ("travel_company_post_delete", D, "travel_company_post_delete", "travel-companies/<int:company_id>/posts/<int:post_id>/delete/"),

    # Public hotel pages and bookings
    ("hotel_page_detail_by_id", "broker_views", "hotel_page_detail_by_id", "hotels/page/<int:pk>/"),
    ("create_hotel_booking", "hotel_travel_views", "create_hotel_booking", "hotels/bookings/create/"),

    # Super admin: offices
    ("super_admin_offices_list", S, "super_admin_offices_list", "super-admin/offices/"),
    ("super_admin_office_create", S, "super_admin_office_create", "super-admin/offices/create/"),
    ("super_admin_office_analytics", S, "super_admin_office_analytics", "super-admin/offices/analytics/"),
    ("super_admin_archived_offices", S, "super_admin_archived_offices", "super-admin/offices/archived/"),
    ("super_admin_office_detail", S, "super_admin_office_detail", "super-admin/offices/<int:office_id>/"),
    ("super_admin_office_edit", S, "super_admin_office_edit", "super-admin/offices/<int:office_id>/edit/"),
    ("super_admin_office_toggle", S, "super_admin_office_toggle", "super-admin/offices/<int:office_id>/toggle/"),
    ("super_admin_office_delete", S, "super_admin_office_delete", "super-admin/offices/<int:office_id>/delete/"),
    ("super_admin_office_restore", S, "super_admin_office_restore", "super-admin/offices/<int:office_id>/restore/"),
    ("super_admin_office_permanent_delete", S, "super_admin_office_permanent_delete", "super-admin/offices/<int:office_id>/permanent-delete/"),
    ("super_admin_office_brokers", S, "super_admin_office_brokers", "super-admin/offices/<int:office_id>/brokers/"),

    # Super admin: platforms and panels
    ("super_admin_platforms_list", S, "super_admin_platforms_list", "super-admin/platforms/"),
    ("super_admin_platform_create", S, "super_admin_platform_create", "super-admin/platforms/create/"),
    ("platform_dashboard", S, "platform_dashboard", "super-admin/platforms/<slug:platform_slug>/dashboard/"),
    ("super_admin_platform_detail", S, "super_admin_platform_detail", "super-admin/platforms/<int:platform_id>/"),
    ("super_admin_platform_edit", S, "super_admin_platform_edit", "super-admin/platforms/<int:platform_id>/edit/"),
    ("super_admin_platform_delete", S, "super_admin_platform_delete", "super-admin/platforms/<int:platform_id>/delete/"),
    ("super_admin_panel_create", S, "super_admin_panel_create", "super-admin/platforms/<int:platform_id>/panels/create/"),
    ("super_admin_panel_edit", S, "super_admin_panel_edit", "super-admin/panels/<int:panel_id>/edit/"),
    ("super_admin_panel_delete", S, "super_admin_panel_delete", "super-admin/panels/<int:panel_id>/delete/"),

    # Super admin: tasks
    ("super_admin_tasks", S, "super_admin_tasks", "super-admin/tasks/"),
    ("super_admin_create_task", S, "super_admin_create_task", "super-admin/tasks/create/"),
    ("super_admin_task_detail", S, "super_admin_task_detail", "super-admin/tasks/<int:task_id>/"),
    ("super_admin_update_task_status", S, "super_admin_update_task_status", "super-admin/tasks/<int:task_id>/status/"),
    ("super_admin_add_task_comment", S, "super_admin_add_task_comment", "super-admin/tasks/<int:task_id>/comments/"),
    ("super_admin_delete_task", S, "super_admin_delete_task", "super-admin/tasks/<int:task_id>/delete/"),

    # Super admin: reports
    ("super_admin_reports", S, "super_admin_reports", "super-admin/reports/"),
    ("super_admin_create_report", S, "super_admin_create_report", "super-admin/reports/create/"),
    ("super_admin_report_detail", S, "super_admin_report_detail", "super-admin/reports/<int:report_id>/"),
    ("super_admin_generate_report", S, "super_admin_generate_report", "super-admin/reports/<int:report_id>/generate/"),
    ("super_admin_delete_report", S, "super_admin_delete_report", "super-admin/reports/<int:report_id>/delete/"),

    # Super admin: notifications and rules
    ("super_admin_notifications", S, "super_admin_notifications", "super-admin/notifications/"),
    ("super_admin_mark_all_read", S, "super_admin_mark_all_read", "super-admin/notifications/read-all/"),
    ("super_admin_mark_notification_read", S, "super_admin_mark_notification_read", "super-admin/notifications/<int:notification_id>/read/"),
    ("super_admin_delete_notification", S, "super_admin_delete_notification", "super-admin/notifications/<int:notification_id>/delete/"),
    ("super_admin_notification_rules", S, "super_admin_notification_rules", "super-admin/notification-rules/"),
    ("super_admin_create_notification_rule", S, "super_admin_create_notification_rule", "super-admin/notification-rules/create/"),
    ("super_admin_toggle_notification_rule", S, "super_admin_toggle_notification_rule", "super-admin/notification-rules/<int:rule_id>/toggle/"),
    ("super_admin_delete_notification_rule", S, "super_admin_delete_notification_rule", "super-admin/notification-rules/<int:rule_id>/delete/"),

    # Super admin: performance and analytics
    ("super_admin_performance_alerts", S, "super_admin_performance_alerts", "super-admin/performance-alerts/"),
    ("super_admin_create_performance_alert", S, "super_admin_create_performance_alert", "super-admin/performance-alerts/create/"),
    ("super_admin_analytics", S, "super_admin_analytics", "super-admin/analytics/"),
    ("super_admin_create_analytics_dashboard", S, "super_admin_create_analytics_dashboard", "super-admin/analytics/dashboards/create/"),
    ("super_admin_api_database_backup", S, "super_admin_api_database_backup", "super-admin/api/database-backup/"),
]

ap = argparse.ArgumentParser()
ap.add_argument('--apply', action='store_true')
args = ap.parse_args()

path = "properties/urls.py"
raw = open(path, "rb").read().decode("utf-8")
sep = "\r\n" if "\r\n" in raw else "\n"
lines = raw.split(sep)

active_names = set(re.findall(r"^\s*(?:re-)?path\(.*?name='([^']+)'",
                              "\n".join(l for l in lines if not l.lstrip().startswith("#")), re.M))
active_paths = set(re.findall(r"^\s*(?:re-)?path\(\s*'([^']*)'",
                             "\n".join(l for l in lines if not l.lstrip().startswith("#")), re.M))
imported = set()
for l in lines:
    if l.lstrip().startswith("#"):
        continue
    m = re.match(r"^\s*from \. import (.+)$", l)
    if m:
        for part in m.group(1).split(","):
            imported.add(part.strip().split(" as ")[-1])

block, problems = [], []
needed_modules = set()
for name, mod, attr, url in ROUTES:
    target = importlib.import_module(f"properties.{mod}")
    if not hasattr(target, attr):
        problems.append(f"{name}: properties.{mod}.{attr} missing")
        continue
    if name in active_names:
        problems.append(f"{name}: name already routed")
        continue
    if url in active_paths:
        problems.append(f"{name}: path '{url}' already used")
        continue
    params = [p for p in re.findall(r"<(?:int|slug|str|uuid):(\w+)>", url)]
    sig = ast.parse(open(f"properties/{mod}.py", encoding="utf-8").read())
    fn = next((n for n in sig.body if isinstance(n, ast.FunctionDef) and n.name == attr), None)
    accepted = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
    for p in params:
        if p not in accepted:
            problems.append(f"{name}: url param {p} not in {mod}.{attr}{accepted}")
    if mod not in imported:
        needed_modules.add(mod)
    block.append(f"    path('{url}', {mod}.{attr}, name='{name}'),")
    active_names.add(name)
    active_paths.add(url)

if problems:
    print("REFUSED:")
    for p in problems:
        print("  " + p)

print(f"routes_to_add={len(block)} blocked={len(problems)}")

if args.apply and not problems:
    close = max(i for i, l in enumerate(lines) if l.strip() == "]")
    header = ["", "    # Routes restored by tools_dev/add_missing_routes.py: views that exist",
              "    # but lost their url() pattern, so every template using them raised NoReverseMatch."]
    lines[close:close] = header + block
    for i, l in enumerate(lines):
        if l.startswith("from . import ") and "contract_api_views" in l:
            for mod in sorted(needed_modules):
                lines.insert(i + 1, f"from . import {mod}")
            break
    open(path, "wb").write(sep.join(lines).encode("utf-8"))
    print("written")
elif args.apply:
    print("not written — resolve the refusals first")
else:
    for line in block:
        print(line)
    print("dry run — use --apply")
