import bpy
from bpy.types import Operator
from bpy.props import FloatProperty, IntProperty


class MESH_OT_add_wall(Operator):
    """Create a wall mesh"""
    bl_idname = "mesh.add_wall"
    bl_label = "Add Wall"
    bl_options = {'REGISTER', 'UNDO'}

    # Wall properties (placeholders for future functionality)
    width: FloatProperty(
        name="Width",
        description="Width of the wall",
        default=2.0,
        min=0.1,
        max=100.0,
    )

    height: FloatProperty(
        name="Height",
        description="Height of the wall",
        default=3.0,
        min=0.1,
        max=100.0,
    )

    thickness: FloatProperty(
        name="Thickness",
        description="Thickness of the wall",
        default=0.2,
        min=0.01,
        max=10.0,
    )

    def execute(self, context):
        """Execute the wall creation operation."""
        # Placeholder - will add wall creation logic later
        self.report({'INFO'}, "Wall Creator operator executed")
        return {'FINISHED'}

    def invoke(self, context, event):
        """Invoke the operator with a property dialog."""
        return context.window_manager.invoke_props_dialog(self)


def menu_func(self, context):
    """Add the wall creator to the Add > Mesh menu."""
    self.layout.operator(MESH_OT_add_wall.bl_idname, icon='MESH_CUBE')


def register():
    """Register the operator and add it to the menu."""
    bpy.utils.register_class(MESH_OT_add_wall)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_func)


def unregister():
    """Unregister the operator and remove it from the menu."""
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_func)
    bpy.utils.unregister_class(MESH_OT_add_wall)


if __name__ == "__main__":
    register()
