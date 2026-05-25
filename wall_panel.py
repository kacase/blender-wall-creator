import bpy
from bpy.types import Panel, PropertyGroup, Operator
from bpy.props import FloatProperty, StringProperty
from mathutils import Vector

from . import wall_utils
from . import floor_reference


# Flag to prevent update loops
_updating_properties = False


class WallProperties(PropertyGroup):
    """Property group for wall parameters."""

    start_x: FloatProperty(
        name="Start X",
        description="X coordinate of wall start",
    )

    start_y: FloatProperty(
        name="Start Y",
        description="Y coordinate of wall start",
    )

    end_x: FloatProperty(
        name="End X",
        description="X coordinate of wall end",
    )

    end_y: FloatProperty(
        name="End Y",
        description="Y coordinate of wall end",
    )

    length: FloatProperty(
        name="Length",
        description="Length of the wall",
        min=0.01,
        update=lambda self, context: update_wall_from_length(self, context)
    )

    angle: FloatProperty(
        name="Angle",
        description="Angle of the wall in degrees",
        update=lambda self, context: update_wall_from_angle(self, context)
    )

    height: FloatProperty(
        name="Height",
        description="Height of the wall",
        default=3.0,
        min=0.1,
    )

    thickness: FloatProperty(
        name="Thickness",
        description="Thickness of the wall",
        default=0.2,
        min=0.01,
    )


def update_wall_from_properties(properties, context):
    """Update wall mesh when properties change."""
    global _updating_properties

    if _updating_properties:
        return

    if not context.active_object or not wall_utils.is_wall(context.active_object):
        return

    wall = context.active_object
    start = Vector((properties.start_x, properties.start_y))
    end = Vector((properties.end_x, properties.end_y))
    floor_z = wall.get('wall_floor_z', floor_reference.get_floor_z(context))

    # Recreate the wall mesh
    recreate_wall(context, wall, start, end, properties.height, properties.thickness, floor_z)


def update_wall_from_length(properties, context):
    """Update wall when length is changed."""
    global _updating_properties

    if _updating_properties:
        return

    if not context.active_object or not wall_utils.is_wall(context.active_object):
        return

    # Calculate new end point based on length and current angle
    import math
    start = Vector((properties.start_x, properties.start_y))
    angle_rad = properties.angle * math.pi / 180.0

    _updating_properties = True
    properties.end_x = start.x + properties.length * math.cos(angle_rad)
    properties.end_y = start.y + properties.length * math.sin(angle_rad)
    _updating_properties = False


def update_wall_from_angle(properties, context):
    """Update wall when angle is changed."""
    global _updating_properties

    if _updating_properties:
        return

    if not context.active_object or not wall_utils.is_wall(context.active_object):
        return

    # Calculate new end point based on current length and new angle
    import math
    start = Vector((properties.start_x, properties.start_y))
    angle_rad = properties.angle * math.pi / 180.0

    _updating_properties = True
    properties.end_x = start.x + properties.length * math.cos(angle_rad)
    properties.end_y = start.y + properties.length * math.sin(angle_rad)
    _updating_properties = False


def recreate_wall(context, wall, start, end, height, thickness, floor_z):
    """Recreate a wall with new parameters."""
    # Store original name and collection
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


class VIEW3D_PT_wall_creator(Panel):
    """Panel for wall creation tools."""
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Wall Creator"
    bl_label = "Wall Creator"

    def draw(self, context):
        layout = self.layout

        # Floor reference section
        box = layout.box()
        box.label(text="Floor Reference", icon='MESH_PLANE')

        if 'wall_creator_floor_z' in context.scene:
            floor_z = context.scene['wall_creator_floor_z']
            floor_ref = context.scene.get('wall_creator_floor_reference', 'None')
            box.label(text=f"Z: {floor_z:.3f}")
            box.label(text=f"Ref: {floor_ref}")
        else:
            box.label(text="No floor set", icon='ERROR')

        box.operator("mesh.set_floor_reference", icon='MESH_PLANE')

        # Wall creation section
        box = layout.box()
        box.label(text="Create Wall", icon='MESH_CUBE')
        box.operator("mesh.add_wall_interactive", icon='GREASEPENCIL')
        box.operator("mesh.add_wall_continuous", text="Continuous Mode", icon='CURVE_PATH')

        # Snapping settings section (collapsible)
        box = layout.box()
        row = box.row()
        row.prop(context.scene, "wall_creator_show_snapping",
                 icon='TRIA_DOWN' if context.scene.get("wall_creator_show_snapping", True) else 'TRIA_RIGHT',
                 icon_only=True, emboss=False)
        row.label(text="Snapping Settings", icon='SNAP_ON')

        if context.scene.get("wall_creator_show_snapping", True):
            snap = context.scene.wall_snapping

            # Tip for precise placement
            row = box.row()
            row.label(text="💡 Tip: Disable all for precise placement", icon='INFO')

            col = box.column(align=True)
            col.prop(snap, "enable_grid_snap", text="Grid Snap")
            if snap.enable_grid_snap:
                col.prop(snap, "grid_size", text="Size")

            col = box.column(align=True)
            col.prop(snap, "enable_angle_snap", text="Angle Snap")
            if snap.enable_angle_snap:
                col.prop(snap, "angle_increment", text="Increment")

            col = box.column(align=True)
            col.prop(snap, "enable_length_snap", text="Length Snap")
            if snap.enable_length_snap:
                col.prop(snap, "length_increment", text="Increment")

            col = box.column(align=True)
            col.prop(snap, "enable_perpendicular", text="Perpendicular")
            col.prop(snap, "enable_parallel", text="Parallel")
            if snap.enable_perpendicular or snap.enable_parallel:
                col.prop(snap, "snap_threshold", text="Threshold °")

        # Wall properties section (shown when a wall is selected)
        if context.active_object and wall_utils.is_wall(context.active_object):
            wall = context.active_object
            props = context.scene.wall_properties

            # Update properties from wall (without triggering updates)
            global _updating_properties
            _updating_properties = True

            if wall.get('wall_start'):
                start = wall['wall_start']
                end = wall['wall_end']
                props.start_x = start[0]
                props.start_y = start[1]
                props.end_x = end[0]
                props.end_y = end[1]

                # Calculate length and angle
                start_vec = Vector(start)
                end_vec = Vector(end)
                props.length = wall_utils.calculate_wall_length(start_vec, end_vec)
                props.angle = wall_utils.calculate_wall_angle(start_vec, end_vec)
                props.height = wall.get('wall_height', 3.0)
                props.thickness = wall.get('wall_thickness', 0.2)

            _updating_properties = False

            box = layout.box()
            box.label(text="Selected Wall Properties", icon='PREFERENCES')

            col = box.column(align=True)
            col.label(text="Start Point:")
            col.prop(props, "start_x")
            col.prop(props, "start_y")

            col = box.column(align=True)
            col.label(text="End Point:")
            col.prop(props, "end_x")
            col.prop(props, "end_y")

            col = box.column(align=True)
            col.prop(props, "length")
            col.prop(props, "angle")

            col = box.column(align=True)
            col.prop(props, "height")
            col.prop(props, "thickness")

            # Apply button
            box.separator()
            box.operator("mesh.update_wall_from_properties", text="Apply Changes", icon='FILE_REFRESH')

        # Floor creation section
        box = layout.box()
        box.label(text="Create Floor", icon='MESH_PLANE')
        box.operator("mesh.create_floor_from_walls", icon='MESH_PLANE')

        # View lock section
        box = layout.box()
        box.label(text="View Control", icon='LOCKVIEW_ON')

        # Check if view is currently locked
        is_locked = False
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        is_locked = space.region_3d.lock_rotation
                        break

        if is_locked:
            box.operator("view3d.toggle_orthographic_top", text="Unlock View", icon='UNLOCKED')
        else:
            box.operator("view3d.toggle_orthographic_top", text="Lock to Top Ortho", icon='LOCKVIEW_ON')


class VIEW3D_OT_toggle_orthographic_top(Operator):
    """Toggle view lock to/from orthographic top view"""
    bl_idname = "view3d.toggle_orthographic_top"
    bl_label = "Toggle Top Ortho View Lock"
    bl_options = {'REGISTER'}

    def execute(self, context):
        """Toggle the view lock to orthographic top."""
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        rv3d = space.region_3d

                        if rv3d.lock_rotation:
                            # Unlock the view
                            rv3d.lock_rotation = False
                            self.report({'INFO'}, "View unlocked - you can rotate freely")
                        else:
                            # Lock to orthographic top view
                            # Set to orthographic
                            rv3d.view_perspective = 'ORTHO'

                            # Set to top view
                            rv3d.view_rotation = (1.0, 0.0, 0.0, 0.0)

                            # Lock rotation
                            rv3d.lock_rotation = True

                            self.report({'INFO'}, "View locked to orthographic top")

                        return {'FINISHED'}

        self.report({'WARNING'}, "No 3D view found")
        return {'CANCELLED'}


def register():
    """Register panel and properties."""
    bpy.utils.register_class(WallProperties)
    bpy.utils.register_class(VIEW3D_PT_wall_creator)
    bpy.utils.register_class(VIEW3D_OT_toggle_orthographic_top)
    bpy.types.Scene.wall_properties = bpy.props.PointerProperty(type=WallProperties)
    bpy.types.Scene.wall_creator_show_snapping = bpy.props.BoolProperty(default=True)


def unregister():
    """Unregister panel and properties."""
    del bpy.types.Scene.wall_creator_show_snapping
    del bpy.types.Scene.wall_properties
    bpy.utils.unregister_class(VIEW3D_OT_toggle_orthographic_top)
    bpy.utils.unregister_class(VIEW3D_PT_wall_creator)
    bpy.utils.unregister_class(WallProperties)


if __name__ == "__main__":
    register()
