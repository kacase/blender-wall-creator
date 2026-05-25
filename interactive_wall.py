import bpy
import bgl
import gpu
from bpy.types import Operator
from bpy.props import FloatProperty, FloatVectorProperty, BoolProperty
from mathutils import Vector
from gpu_extras.batch import batch_for_shader
import math

from . import wall_utils
from . import floor_reference


# Global storage for draw handlers (can't store in operator properties)
_draw_handlers = {}


class MESH_OT_add_wall_interactive(Operator):
    """Interactively place a wall by clicking start and end points"""
    bl_idname = "mesh.add_wall_interactive"
    bl_label = "Add Wall (Interactive)"
    bl_options = {'REGISTER', 'UNDO'}

    # Wall properties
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

    start_x: FloatProperty(name="Start X", default=0.0)
    start_y: FloatProperty(name="Start Y", default=0.0)
    end_x: FloatProperty(name="End X", default=0.0)
    end_y: FloatProperty(name="End Y", default=0.0)

    # Internal state - must be class variables for Blender
    first_point_set: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    start_point_x: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    start_point_y: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    current_point_x: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    current_point_y: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    snapped_endpoint_x: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    snapped_endpoint_y: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    has_snapped_endpoint: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})

    def modal(self, context, event):
        """Handle mouse events for interactive wall placement."""
        context.area.tag_redraw()

        if event.type in {'RIGHTMOUSE', 'ESC'}:
            self.cleanup(context)
            return {'CANCELLED'}

        elif event.type == 'MOUSEMOVE':
            # Get mouse position in 3D space
            coord = event.mouse_region_x, event.mouse_region_y
            current_point = self.get_3d_location(context, coord)

            if current_point:
                self.current_point_x = current_point.x
                self.current_point_y = current_point.y

                # Check for nearby wall endpoints to snap to (smaller threshold for less interference)
                wall, endpoint, is_start = wall_utils.find_nearby_wall_endpoint(
                    context, current_point, threshold=0.15
                )
                if endpoint:
                    self.snapped_endpoint_x = endpoint.x
                    self.snapped_endpoint_y = endpoint.y
                    self.has_snapped_endpoint = True
                    self.current_point_x = endpoint.x
                    self.current_point_y = endpoint.y
                else:
                    self.has_snapped_endpoint = False

                # Update preview if first point is set
                if self.first_point_set:
                    self.update_preview(context)

        elif event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            if not self.first_point_set:
                # Set first point
                coord = event.mouse_region_x, event.mouse_region_y
                start_point = self.get_3d_location(context, coord)

                if start_point:
                    # Check for snap to existing wall endpoint
                    wall, endpoint, is_start = wall_utils.find_nearby_wall_endpoint(
                        context, start_point, threshold=0.15
                    )
                    if endpoint:
                        start_point = Vector((endpoint.x, endpoint.y))

                    self.start_x = start_point.x
                    self.start_y = start_point.y
                    self.start_point_x = start_point.x
                    self.start_point_y = start_point.y
                    self.first_point_set = True
                    self.report({'INFO'}, "Click to set end point (or press ESC to cancel)")
            else:
                # Set second point and create wall
                self.end_x = self.current_point_x
                self.end_y = self.current_point_y

                # Check if wall has meaningful length
                start = Vector((self.start_x, self.start_y))
                end = Vector((self.end_x, self.end_y))
                length = (end - start).length

                if length < 0.01:
                    self.report({'WARNING'}, "Wall too short - move mouse and click again")
                    return {'RUNNING_MODAL'}

                # Create the wall
                self.create_wall(context)
                self.cleanup(context)
                return {'FINISHED'}

        return {'RUNNING_MODAL'}

    def invoke(self, context, event):
        """Start the interactive wall placement."""
        if context.area.type == 'VIEW_3D':
            # Initialize state
            self.first_point_set = False
            self.has_snapped_endpoint = False

            # Add draw handler - store globally
            args = (self, context)
            handle = bpy.types.SpaceView3D.draw_handler_add(
                draw_callback_px, args, 'WINDOW', 'POST_VIEW'
            )
            # Store with unique key based on operator instance
            _draw_handlers['interactive'] = handle

            context.window_manager.modal_handler_add(self)
            self.report({'INFO'}, "Click to place start point (or press ESC to cancel)")
            return {'RUNNING_MODAL'}
        else:
            self.report({'WARNING'}, "View3D not found, cannot run operator")
            return {'CANCELLED'}

    def get_3d_location(self, context, coord):
        """Convert 2D mouse coordinates to 3D location on floor plane."""
        from bpy_extras import view3d_utils

        region = context.region
        rv3d = context.region_data

        # Convert mouse coordinates to 3D view ray
        view_vector = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
        ray_origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)

        # Get floor Z coordinate
        floor_z = floor_reference.get_floor_z(context)

        # Calculate intersection with floor plane (Z = floor_z)
        if abs(view_vector.z) > 0.0001:
            # Parametric ray equation: point = origin + t * direction
            # Solve for t when z = floor_z
            t = (floor_z - ray_origin.z) / view_vector.z
            intersection = ray_origin + t * view_vector
            return Vector((intersection.x, intersection.y))

        return None

    def update_preview(self, context):
        """Update the preview wall mesh."""
        start_point = Vector((self.start_point_x, self.start_point_y))
        current_point = Vector((self.current_point_x, self.current_point_y))

        # Remove old preview
        preview_name = "Wall_Preview"
        if preview_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[preview_name], do_unlink=True)

        # Create preview wall
        floor_z = floor_reference.get_floor_z(context)
        preview_obj = wall_utils.create_wall_mesh(
            start_point,
            current_point,
            self.height,
            self.thickness,
            floor_z
        )

        # Make it semi-transparent
        preview_obj.display_type = 'WIRE'
        preview_obj.name = preview_name

        # Link to scene
        context.collection.objects.link(preview_obj)

    def create_wall(self, context):
        """Create the final wall."""
        start = Vector((self.start_x, self.start_y))
        end = Vector((self.end_x, self.end_y))
        floor_z = floor_reference.get_floor_z(context)

        # Create wall
        wall_obj = wall_utils.create_wall_mesh(
            start, end, self.height, self.thickness, floor_z
        )

        # Add to wall collection
        wall_collection = wall_utils.get_wall_collection(context)
        wall_collection.objects.link(wall_obj)

        # Calculate properties
        length = wall_utils.calculate_wall_length(start, end)
        angle = wall_utils.calculate_wall_angle(start, end)

        self.report({'INFO'}, f"Wall created: Length={length:.2f}m, Angle={angle:.1f}°")

    def cleanup(self, context):
        """Clean up the operator state."""
        # Remove preview object
        preview_name = "Wall_Preview"
        if preview_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[preview_name], do_unlink=True)

        # Remove draw handler
        if 'interactive' in _draw_handlers:
            bpy.types.SpaceView3D.draw_handler_remove(_draw_handlers['interactive'], 'WINDOW')
            del _draw_handlers['interactive']

        context.area.tag_redraw()


def draw_callback_px(self, context):
    """Draw preview lines and snap indicators."""
    if not self.first_point_set:
        return

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    floor_z = floor_reference.get_floor_z(context)

    # Draw line from start to current point
    coords = [
        (self.start_point_x, self.start_point_y, floor_z),
        (self.current_point_x, self.current_point_y, floor_z)
    ]

    batch = batch_for_shader(shader, 'LINES', {"pos": coords})
    shader.bind()
    shader.uniform_float("color", (0.2, 0.8, 0.2, 1.0))
    batch.draw(shader)

    # Draw snap indicator
    if self.has_snapped_endpoint:
        # Draw circle at snap point
        snap_coords = []
        num_segments = 16
        radius = 0.3
        for i in range(num_segments + 1):
            angle = (i / num_segments) * 2 * math.pi
            x = self.snapped_endpoint_x + radius * math.cos(angle)
            y = self.snapped_endpoint_y + radius * math.sin(angle)
            snap_coords.append((x, y, floor_z))

        batch = batch_for_shader(shader, 'LINE_STRIP', {"pos": snap_coords})
        shader.bind()
        shader.uniform_float("color", (1.0, 0.5, 0.0, 1.0))
        batch.draw(shader)


def register():
    """Register the interactive wall operator."""
    bpy.utils.register_class(MESH_OT_add_wall_interactive)


def unregister():
    """Unregister the interactive wall operator."""
    bpy.utils.unregister_class(MESH_OT_add_wall_interactive)


if __name__ == "__main__":
    register()
