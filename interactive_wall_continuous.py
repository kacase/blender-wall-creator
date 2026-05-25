import bpy
import gpu
from bpy.types import Operator
from bpy.props import FloatProperty, BoolProperty, StringProperty, IntProperty
from mathutils import Vector
from gpu_extras.batch import batch_for_shader
import math
import json

from . import wall_utils
from . import floor_reference
from . import snapping_utils


# Global storage for draw handlers (can't store in operator properties)
_draw_handlers = {}


class MESH_OT_add_wall_continuous(Operator):
    """Continuously place walls by clicking points - Space to finish, Ctrl+Z to undo last segment"""
    bl_idname = "mesh.add_wall_continuous"
    bl_label = "Add Walls (Continuous)"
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

    # Internal state stored as properties
    points_data: StringProperty(default="[]", options={'HIDDEN', 'SKIP_SAVE'})
    wall_names: StringProperty(default="[]", options={'HIDDEN', 'SKIP_SAVE'})
    current_point_x: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    current_point_y: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    has_current_point: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    snapped_endpoint_x: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    snapped_endpoint_y: FloatProperty(default=0.0, options={'HIDDEN', 'SKIP_SAVE'})
    has_snapped_endpoint: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    snap_mode: StringProperty(default="", options={'HIDDEN', 'SKIP_SAVE'})
    reference_wall_name: StringProperty(default="", options={'HIDDEN', 'SKIP_SAVE'})

    def modal(self, context, event):
        """Handle mouse events for continuous wall placement."""
        context.area.tag_redraw()

        # ESC or Right-click to cancel
        if event.type in {'RIGHTMOUSE', 'ESC'}:
            num_walls = len(json.loads(self.wall_names))
            self.cleanup(context)
            self.report({'INFO'}, f"Cancelled. Created {num_walls} walls")
            return {'CANCELLED'}

        # Space to finish
        elif event.type == 'SPACE' and event.value == 'PRESS':
            num_walls = len(json.loads(self.wall_names))
            self.cleanup(context)
            self.report({'INFO'}, f"Finished. Created {num_walls} walls")
            return {'FINISHED'}

        # Ctrl+Z to undo last wall
        elif event.type == 'Z' and event.value == 'PRESS' and event.ctrl:
            if self.undo_last_wall(context):
                num_walls = len(json.loads(self.wall_names))
                self.report({'INFO'}, f"Undone. {num_walls} walls remaining")
            return {'RUNNING_MODAL'}

        elif event.type == 'MOUSEMOVE':
            # Get mouse position in 3D space
            coord = event.mouse_region_x, event.mouse_region_y
            raw_point = self.get_3d_location(context, coord)

            if raw_point:
                self.has_current_point = True

                # Get snapping settings
                snap_settings = context.scene.wall_snapping

                # Get points list
                points = json.loads(self.points_data)

                # First check for endpoint snapping (smaller threshold for less interference)
                wall, endpoint, is_start = wall_utils.find_nearby_wall_endpoint(
                    context, raw_point, threshold=0.15
                )

                if endpoint:
                    # Snap to existing wall endpoint
                    self.snapped_endpoint_x = endpoint.x
                    self.snapped_endpoint_y = endpoint.y
                    self.has_snapped_endpoint = True
                    self.current_point_x = endpoint.x
                    self.current_point_y = endpoint.y
                    self.snap_mode = "endpoint"
                    self.reference_wall_name = ""
                else:
                    self.has_snapped_endpoint = False

                    # Apply enhanced snapping if we have a start point
                    if len(points) > 0:
                        start_point = Vector(points[-1])
                        snapped, snap_info = snapping_utils.apply_snapping(
                            context, start_point, raw_point, snap_settings
                        )
                        self.current_point_x = snapped.x
                        self.current_point_y = snapped.y

                        # Set snap mode for visual feedback
                        if snap_info.get('perpendicular'):
                            self.snap_mode = "perpendicular"
                            ref_wall = snap_info.get('reference_wall')
                            self.reference_wall_name = ref_wall.name if ref_wall else ""
                        elif snap_info.get('parallel'):
                            self.snap_mode = "parallel"
                            ref_wall = snap_info.get('reference_wall')
                            self.reference_wall_name = ref_wall.name if ref_wall else ""
                        elif snap_info.get('angle'):
                            self.snap_mode = "angle"
                            self.reference_wall_name = ""
                        else:
                            self.snap_mode = "normal"
                            self.reference_wall_name = ""
                    else:
                        # No start point yet, just apply grid snap
                        if snap_settings.enable_grid_snap:
                            snapped = snapping_utils.snap_to_grid(
                                raw_point, snap_settings.grid_size
                            )
                            self.current_point_x = snapped.x
                            self.current_point_y = snapped.y
                            self.snap_mode = "grid"
                        else:
                            self.current_point_x = raw_point.x
                            self.current_point_y = raw_point.y
                            self.snap_mode = "normal"
                        self.reference_wall_name = ""

                # Update preview
                if len(points) > 0:
                    self.update_preview(context)

        elif event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            if self.has_current_point:
                # Add point
                points = json.loads(self.points_data)

                # Check if this point is too close to the last point
                if len(points) > 0:
                    last_point = Vector(points[-1])
                    current_point = Vector((self.current_point_x, self.current_point_y))
                    if (current_point - last_point).length < 0.01:
                        self.report({'WARNING'}, "Point too close to previous - move mouse further")
                        return {'RUNNING_MODAL'}

                points.append([self.current_point_x, self.current_point_y])
                self.points_data = json.dumps(points)

                # Create wall if we have at least 2 points
                if len(points) >= 2:
                    self.create_wall_segment(context)

                # Report status
                num_points = len(points)
                num_walls = len(json.loads(self.wall_names))
                if num_points == 1:
                    self.report({'INFO'}, "Click next point | Space: finish | Ctrl+Z: undo | ESC: cancel")
                else:
                    start = Vector(points[-2])
                    end = Vector(points[-1])
                    length = wall_utils.calculate_wall_length(start, end)
                    self.report({'INFO'},
                               f"Wall {num_walls}: {length:.2f}m | Space: finish | Ctrl+Z: undo")

        return {'RUNNING_MODAL'}

    def invoke(self, context, event):
        """Start the continuous wall placement."""
        if context.area.type == 'VIEW_3D':
            # Initialize state
            self.points_data = "[]"
            self.wall_names = "[]"
            self.has_current_point = False
            self.has_snapped_endpoint = False
            self.snap_mode = "normal"
            self.reference_wall_name = ""

            # Add draw handler - store globally
            args = (self, context)
            handle = bpy.types.SpaceView3D.draw_handler_add(
                draw_continuous_callback, args, 'WINDOW', 'POST_VIEW'
            )
            _draw_handlers['continuous'] = handle

            context.window_manager.modal_handler_add(self)
            self.report({'INFO'}, "Click to place points | Space: finish | Ctrl+Z: undo | ESC: cancel")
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
        points = json.loads(self.points_data)
        if len(points) == 0 or not self.has_current_point:
            return

        # Remove old preview
        preview_name = "Wall_Preview_Continuous"
        if preview_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[preview_name], do_unlink=True)

        # Create preview wall from last point to current
        floor_z = floor_reference.get_floor_z(context)
        last_point = Vector(points[-1])
        current_point = Vector((self.current_point_x, self.current_point_y))

        preview_obj = wall_utils.create_wall_mesh(
            last_point,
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

    def create_wall_segment(self, context):
        """Create a wall between the last two points."""
        points = json.loads(self.points_data)
        start = Vector(points[-2])
        end = Vector(points[-1])
        floor_z = floor_reference.get_floor_z(context)

        # Create wall
        wall_obj = wall_utils.create_wall_mesh(
            start, end, self.height, self.thickness, floor_z
        )

        # Add to wall collection
        wall_collection = wall_utils.get_wall_collection(context)
        wall_collection.objects.link(wall_obj)

        # Store wall name for potential undo
        wall_names = json.loads(self.wall_names)
        wall_names.append(wall_obj.name)
        self.wall_names = json.dumps(wall_names)

    def undo_last_wall(self, context):
        """Undo the last created wall segment."""
        wall_names = json.loads(self.wall_names)

        if len(wall_names) > 0:
            # Remove last wall
            last_wall_name = wall_names.pop()
            if last_wall_name in bpy.data.objects:
                bpy.data.objects.remove(bpy.data.objects[last_wall_name], do_unlink=True)

            self.wall_names = json.dumps(wall_names)

            # Remove last point
            points = json.loads(self.points_data)
            if len(points) > 0:
                points.pop()
                self.points_data = json.dumps(points)

            return True
        return False

    def cleanup(self, context):
        """Clean up the operator state."""
        # Remove preview object
        preview_name = "Wall_Preview_Continuous"
        if preview_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[preview_name], do_unlink=True)

        # Remove draw handler
        if 'continuous' in _draw_handlers:
            bpy.types.SpaceView3D.draw_handler_remove(_draw_handlers['continuous'], 'WINDOW')
            del _draw_handlers['continuous']

        context.area.tag_redraw()


def draw_continuous_callback(self, context):
    """Draw preview lines, snap indicators, and guides."""
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    floor_z = floor_reference.get_floor_z(context)

    points = json.loads(self.points_data)

    # Draw all placed points
    if len(points) > 0:
        # Draw points as small circles
        for point_data in points:
            circle_coords = []
            num_segments = 12
            radius = 0.15
            for i in range(num_segments + 1):
                angle = (i / num_segments) * 2 * math.pi
                x = point_data[0] + radius * math.cos(angle)
                y = point_data[1] + radius * math.sin(angle)
                circle_coords.append((x, y, floor_z))

            batch = batch_for_shader(shader, 'LINE_STRIP', {"pos": circle_coords})
            shader.bind()
            shader.uniform_float("color", (0.2, 0.8, 0.2, 1.0))
            batch.draw(shader)

    # Draw line from last point to current position
    if len(points) > 0 and self.has_current_point:
        coords = [
            (points[-1][0], points[-1][1], floor_z),
            (self.current_point_x, self.current_point_y, floor_z)
        ]

        batch = batch_for_shader(shader, 'LINES', {"pos": coords})
        shader.bind()

        # Color based on snap type
        if self.snap_mode == "perpendicular":
            shader.uniform_float("color", (1.0, 0.0, 1.0, 1.0))  # Magenta
        elif self.snap_mode == "parallel":
            shader.uniform_float("color", (0.0, 1.0, 1.0, 1.0))  # Cyan
        elif self.snap_mode == "angle":
            shader.uniform_float("color", (1.0, 1.0, 0.0, 1.0))  # Yellow
        else:
            shader.uniform_float("color", (0.2, 0.8, 0.2, 1.0))  # Green

        batch.draw(shader)

        # Draw reference wall highlight for parallel/perpendicular
        if self.reference_wall_name and self.reference_wall_name in bpy.data.objects:
            ref_wall = bpy.data.objects[self.reference_wall_name]
            if wall_utils.is_wall(ref_wall):
                ref_start = Vector(ref_wall['wall_start'])
                ref_end = Vector(ref_wall['wall_end'])
                ref_coords = [
                    (ref_start.x, ref_start.y, floor_z),
                    (ref_end.x, ref_end.y, floor_z)
                ]
                batch = batch_for_shader(shader, 'LINES', {"pos": ref_coords})
                shader.bind()

                if self.snap_mode == "perpendicular":
                    shader.uniform_float("color", (1.0, 0.0, 1.0, 0.5))
                elif self.snap_mode == "parallel":
                    shader.uniform_float("color", (0.0, 1.0, 1.0, 0.5))

                batch.draw(shader)

    # Draw endpoint snap indicator
    if self.has_snapped_endpoint:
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
        shader.uniform_float("color", (1.0, 0.5, 0.0, 1.0))  # Orange
        batch.draw(shader)


def register():
    """Register the continuous wall operator."""
    bpy.utils.register_class(MESH_OT_add_wall_continuous)


def unregister():
    """Unregister the continuous wall operator."""
    bpy.utils.unregister_class(MESH_OT_add_wall_continuous)


if __name__ == "__main__":
    register()
