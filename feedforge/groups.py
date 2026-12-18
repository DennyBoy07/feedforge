"""Product groups: assign different designs by category, promotion or rules.

A group is {"name": ..., "design": <template name>, "criteria": <rule-dict>}.
The criteria use the same condition shape as feedforge.rules.
"""

from .rules import evaluate_condition


def assign_group(product, groups):
    """Return the name of the first group whose criteria match, else None."""
    for group in groups or []:
        criteria = group.get("criteria")
        if criteria is None or evaluate_condition(product, criteria):
            return group.get("name")
    return None


def group_products(products, groups):
    """Bucket products by group name. Ungrouped products go under None."""
    result = {}
    for product in products or []:
        name = assign_group(product, groups)
        result.setdefault(name, []).append(product)
    return result
