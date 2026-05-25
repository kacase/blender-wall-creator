bl_info = {
    "name": "Wall Creator",
    "author": "Your Name",
    "version": (1, 0, 0),
    "blender": (4, 4, 0),
    "location": "View3D > Add > Mesh",
    "description": "Create walls in Blender",
    "category": "Add Mesh",
}

import bpy
from . import wall_operator
from . import floor_reference
from . import interactive_wall
from . import interactive_wall_continuous
from . import wall_panel
from . import wall_edit
from . import floor_creator
from . import snapping_utils


def register():
    """Register the addon's classes and operators."""
    snapping_utils.register()
    floor_reference.register()
    wall_operator.register()
    interactive_wall.register()
    interactive_wall_continuous.register()
    wall_edit.register()
    wall_panel.register()
    floor_creator.register()


def unregister():
    """Unregister the addon's classes and operators."""
    floor_creator.unregister()
    wall_panel.unregister()
    wall_edit.unregister()
    interactive_wall_continuous.unregister()
    interactive_wall.unregister()
    wall_operator.unregister()
    floor_reference.unregister()
    snapping_utils.unregister()


if __name__ == "__main__":
    register()
