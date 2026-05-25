import bpy
from bpy.types import Operator
from mathutils import Vector

from . import wall_utils
from . import floor_reference


class MESH_OT_update_wall_from_properties(Operator):
    """Update the selected wall from the properties panel"""
    bl_idname = "mesh.update_wall_from_properties"
    bl_label = "Apply Changes"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        """Update the wall mesh from properties."""
        if not context.active_object or not wall_utils.is_wall(context.active_object):
            self.report({'ERROR'}, "No wall selected")
            return {'CANCELLED'}

        wall = context.active_object
        props = context.scene.wall_properties

        # Get the new parameters
        start = Vector((props.start_x, props.start_y))
        end = Vector((props.end_x, props.end_y))
        floor_z = wall.get('wall_floor_z', floor_reference.get_floor_z(context))

        # Recreate the wall
        self.recreate_wall(context, wall, start, end, props.height, props.thickness, floor_z)

        self.report({'INFO'}, "Wall updated")
        return {'FINISHED'}

    def recreate_wall(self, context, wall, start, end, height, thickness, floor_z):
        """Recreate a wall with new parameters."""
        # Store original name and collections
        original_name = wall.name
        collections = list(wall.users_collection)

        # Remove old wall
        bpy.data.objects.remove(wall, do_unlink=True)

        # Create new wall
        new_wall = wall_utils.create_wall_mesh(start, end, height, thickness, floor_z)
        new_wall.name = original_name

        # Link to original collections
        for collection in collections:
            collection.objects.link(new_wall)

        # If not in any collection, link to scene collection
        if not collections:
            context.scene.collection.objects.link(new_wall)

        # Select the new wall
        new_wall.select_set(True)
        context.view_layer.objects.active = new_wall

        # Force viewport update
        context.view_layer.update()


def register():
    """Register the wall edit operator."""
    bpy.utils.register_class(MESH_OT_update_wall_from_properties)


def unregister():
    """Unregister the wall edit operator."""
    bpy.utils.unregister_class(MESH_OT_update_wall_from_properties)


if __name__ == "__main__":
    register()
