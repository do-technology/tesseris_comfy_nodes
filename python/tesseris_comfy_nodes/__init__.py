"""OnCloud Studio custom nodes for ComfyUI: input markers, Load version, Render and float EXR sequences."""

__version__ = "0.1.0"

from .nodes import MARKERS, NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, OUTPUTS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "MARKERS", "OUTPUTS"]
