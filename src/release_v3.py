"""Order-price implementation with stricter input validation."""
def order_cents(cents):
    if type(cents) is not int or cents <= 0:
        raise ValueError('invalid cents')
    return cents
