from django import template

register = template.Library()

@register.filter
def mul(value, arg):
    """Multiplies the value with the arg."""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        try:
            return value * arg
        except Exception:
            return ''