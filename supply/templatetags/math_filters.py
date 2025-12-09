from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    """Multiply the value by the given argument"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, arg):
    """Divide the value by the given argument"""
    try:
        if float(arg) == 0:
            return 0
        return float(value) / float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def peso_currency(value):
    """Format value as Philippine Peso with comma separators"""
    try:
        # Convert to float and format with 2 decimal places
        formatted = "{:,.2f}".format(float(value))
        return f"₱{formatted}"
    except (ValueError, TypeError):
        return "₱0.00"
