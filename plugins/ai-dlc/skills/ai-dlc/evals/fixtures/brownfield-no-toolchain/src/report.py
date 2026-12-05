"""Plain-text inventory report."""
from inventory import low_stock, total_units


def render(rows):
    lines = [f"total units: {total_units(rows)}"]
    lines += [f"low stock: {sku}" for sku in low_stock(rows)]
    return "\n".join(lines) + "\n"
