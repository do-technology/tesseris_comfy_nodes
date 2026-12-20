"""OnCloud Studio custom nodes for ComfyUI: input markers, Load version, Render and float EXR sequences, and the OnCloud
menu and panel of the workstation frontend (``web/oncloud.js``)."""

__version__ = "0.3.0"

from .nodes import MARKERS, NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, OUTPUTS

WEB_DIRECTORY = "./web"

PROXY_SECRET_ENV = "ONCLOUD_PROXY_SECRET"
PROXY_SECRET_HEADER = "X-OnCloud-Proxy"


def proxy_only_middleware(secret):
    """An aiohttp middleware for ComfyUI's server: every request must carry the audit proxy's secret header, so a
    page that reaches the engine's loopback port directly (DNS rebinding) is refused (P8, REQ-47)."""
    import hmac

    from aiohttp import web

    @web.middleware
    async def proxy_only(request, handler):
        if not hmac.compare_digest(request.headers.get(PROXY_SECRET_HEADER, ""), secret):
            return web.Response(status=403, text="Only the OnCloud audit proxy talks to ComfyUI.")
        return await handler(request)

    return proxy_only


def _install_proxy_guard():
    import os

    secret = os.environ.get(PROXY_SECRET_ENV)
    if not secret:
        return False
    try:
        from server import PromptServer
    except ImportError:
        return False
    PromptServer.instance.app.middlewares.append(proxy_only_middleware(secret))
    return True


_install_proxy_guard()

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "MARKERS", "OUTPUTS", "WEB_DIRECTORY"]
