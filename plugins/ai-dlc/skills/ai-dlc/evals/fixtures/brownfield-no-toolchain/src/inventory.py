"""Stock levels for the warehouse inventory."""


def total_units(rows):
    """Sum the quantity column of (sku, quantity) rows."""
    return sum(quantity for _sku, quantity in rows)


def low_stock(rows, threshold=5):
    return [sku for sku, quantity in rows if quantity < threshold]
