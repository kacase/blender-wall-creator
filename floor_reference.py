import bpy
from bpy.types import Operator
from bpy.props import StringProperty


class MESH_OT_set_floor_reference(Operator):
    """Set a plane as the floor reference for wall creation"""
    bl_idname = "mesh.set_floor_reference"
    bl_label = "Set Floor Reference"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        """Set the selected plane as the floor reference."""
        selected_objects = context.selected_objects

        if not selected_objects:
            self.report({'ERROR'}, "No object selected")
            return {'CANCELLED'}

        if len(selected_objects) > 1:
            self.report({'ERROR'}, "Please select only one plane")
            return {'CANCELLED'}

        obj = selected_objects[0]

        if obj.type != 'MESH':
            self.report({'ERROR'}, "Selected object must be a mesh")
            return {'CANCELLED'}

        # Get the Z coordinate of the object (use world space location)
        floor_z = obj.matrix_world.translation.z

        # Store in scene custom properties
        context.scene['wall_creator_floor_z'] = floor_z
        context.scene['wall_creator_floor_reference'] = obj.name

        self.report({'INFO'}, f"Floor reference set to Z={floor_z:.3f}")
        return {'FINISHED'}


def get_floor_z(context):
    """Get the floor Z coordinate from scene properties."""
    if 'wall_creator_floor_z' in context.scene:
        return context.scene['wall_creator_floor_z']
    return 0.0


def register():
    """Register the floor reference operator."""
    bpy.utils.register_class(MESH_OT_set_floor_reference)


def unregister():
    """Unregister the floor reference operator."""
    bpy.utils.unregister_class(MESH_OT_set_floor_reference)


if __name__ == "__main__":
    register()
