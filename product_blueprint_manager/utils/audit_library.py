"""Read-only preflight for all accessible blueprints from an Odoo shell."""

from odoo.exceptions import ValidationError

from .svg import parse_drawing, prepare_flow_text


def audit_library(env):
    """Return checked count and one diagnostic per failed record, without writes."""
    plans = env["product.blueprint"].with_context(active_test=False, bin_size=False)
    failures = []
    count = 0
    for plan in plans.search([], order="id").with_prefetch([]):
        count += 1
        try:
            if not plan.file:
                raise ValidationError("SVG missing")
            root, _size = parse_drawing(plan.file)
            prepare_flow_text(root)
        except ValidationError as exc:
            failures.append((plan.id, plan.display_name, str(exc)))
    return count, failures
