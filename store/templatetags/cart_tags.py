from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def cart_item_count(context):
    """Get total number of items in cart"""
    request = context['request']
    cart = request.session.get('cart', {})
    return sum(item.get('quantity', 0) for item in cart.values())


@register.filter
def multiply(value, arg):
    """Multiply two numbers"""
    return value * arg
