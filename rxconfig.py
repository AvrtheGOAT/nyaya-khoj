import reflex as rx
from reflex_base.plugins.sitemap import SitemapPlugin

config = rx.Config(
    app_name="nyaya",
    show_built_with_reflex=False,
    disable_plugins=[SitemapPlugin],
)
