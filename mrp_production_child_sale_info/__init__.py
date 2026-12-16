from . import models


def post_init_hook(env):
    attributes = env["product.attribute"].with_context(lang=None, active_test=False)
    attributes.search([("name", "=", "Altura")]).write({"mrp_cut_height": True})
