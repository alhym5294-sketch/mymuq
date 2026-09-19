# Django Settings Configuration

## Active Settings File

**CURRENT:** `dalal_project/settings.py`

This is the ONLY settings file currently used by the application.

## Files in this directory

- ✅ **settings.py** - ACTIVE production settings
- ❌ **settings_production.py.DISABLED** - OLD/UNUSED (renamed to prevent confusion)

## How Django finds settings

1. `manage.py` sets: `DJANGO_SETTINGS_MODULE = 'dalal_project.settings'`
2. `wsgi.py` sets: `DJANGO_SETTINGS_MODULE = 'dalal_project.settings'`
3. Railway/Docker uses these defaults

## To verify active settings

```python
python manage.py diffsettings
```

## Important Notes

- **DO NOT** edit `settings_production.py.DISABLED`
- All production configuration is in `settings.py`
- `settings.py` already handles production vs development via environment variables
