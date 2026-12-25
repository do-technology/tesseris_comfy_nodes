"""OnCloud Studio custom nodes for ComfyUI: input markers, Load version, Load LoRA, Render and float EXR sequences, and the OnCloud
menu and panel of the workstation frontend (``web/oncloud.js``)."""

__version__ = "0.6.0"

from .nodes import MARKERS, NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, OUTPUTS

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "MARKERS", "OUTPUTS", "WEB_DIRECTORY"]
