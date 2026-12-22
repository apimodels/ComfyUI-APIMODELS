"""ComfyUI-APIMODELS: every hosted image, video, audio and language model of https://apimodels.app in ComfyUI,
with one API key and no GPU.

apimodels_nodes/nodes.py   the general nodes: pick any model from the live model list
apimodels_nodes/legacy.py  the four model-specific nodes of v1.0, kept so saved workflows keep working
"""

from .apimodels_nodes.legacy import NODE_CLASS_MAPPINGS as _LEGACY, NODE_DISPLAY_NAME_MAPPINGS as _LEGACY_NAMES
from .apimodels_nodes.nodes import NODE_CLASS_MAPPINGS as _GENERAL, NODE_DISPLAY_NAME_MAPPINGS as _GENERAL_NAMES
from .apimodels_nodes.nodes_3d import NODE_CLASS_MAPPINGS as _3D, NODE_DISPLAY_NAME_MAPPINGS as _3D_NAMES

NODE_CLASS_MAPPINGS = {**_GENERAL, **_3D, **_LEGACY}
NODE_DISPLAY_NAME_MAPPINGS = {**_GENERAL_NAMES, **_3D_NAMES, **_LEGACY_NAMES}
WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
