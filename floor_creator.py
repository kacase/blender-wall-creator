import bpy
import bmesh
from bpy.types import Operator
from mathutils import Vector, geometry
from mathutils.geometry import convex_hull_2d

from . import wall_utils
from . import floor_reference


class MESH_OT_create_floor_from_walls(Operator):
    """Create a floor plane from selected walls"""
    bl_idname = "mesh.create_floor_from_walls"
    bl_label = "Create Floor from Walls"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        """Create a floor plane from selected walls."""
        # Get selected walls
        selected_walls = [obj for obj in context.selected_objects if wall_utils.is_wall(obj)]

        if len(selected_walls) < 3:
            self.report({'ERROR'}, "Please select at least 3 walls to create a floor")
            return {'CANCELLED'}

        # Collect all wall endpoints
        points_2d = []
        for wall in selected_walls:
            start = Vector(wall['wall_start'])
            end = Vector(wall['wall_end'])
            points_2d.append(start)
            points_2d.append(end)

        # Remove duplicate points
        unique_points = []
        for point in points_2d:
            is_duplicate = False
            for existing in unique_points:
                if (point - existing).length < 0.001:
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique_points.append(point)

        if len(unique_points) < 3:
            self.report({'ERROR'}, "Not enough unique points to create a floor")
            return {'CANCELLED'}

        # Create convex hull of points
        try:
            hull_indices = convex_hull_2d(unique_points)
            hull_points = [unique_points[i] for i in hull_indices]
        except Exception as e:
            self.report({'ERROR'}, f"Failed to create floor: {str(e)}")
            return {'CANCELLED'}

        # Get floor Z coordinate
        floor_z = floor_reference.get_floor_z(context)

        # Create floor mesh
        floor_mesh = self.create_floor_mesh(hull_points, floor_z)

        if not floor_mesh:
            self.report({'ERROR'}, "Failed to create floor mesh")
            return {'CANCELLED'}

        # Create floor object
        floor_obj = bpy.data.objects.new("Floor", floor_mesh)
        floor_obj['is_floor'] = True
        floor_obj['floor_z'] = floor_z

        # Add to wall collection
        wall_collection = wall_utils.get_wall_collection(context)
        wall_collection.objects.link(floor_obj)

        # Select the new floor
        bpy.ops.object.select_all(action='DESELECT')
        floor_obj.select_set(True)
        context.view_layer.objects.active = floor_obj

        self.report({'INFO'}, f"Floor created with {len(hull_points)} points")
        return {'FINISHED'}

    def create_floor_mesh(self, points, floor_z):
        """
        Create a floor mesh from a list of 2D points.

        Args:
            points: List of 2D Vector points
            floor_z: Z coordinate for the floor

        Returns:
            Created mesh
        """
        mesh = bpy.data.meshes.new("Floor")
        bm = bmesh.new()

        # Create vertices at floor Z
        verts = []
        for point in points:
            v = bm.verts.new((point.x, point.y, floor_z))
            verts.append(v)

        bm.verts.ensure_lookup_table()

        # Create face
        if len(verts) >= 3:
            try:
                bm.faces.new(verts)
            except Exception as e:
                print(f"Error creating face: {e}")
                bm.free()
                return None

        # Calculate normals
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        bm.to_mesh(mesh)
        bm.free()

        return mesh


def register():
    """Register the floor creator operator."""
    bpy.utils.register_class(MESH_OT_create_floor_from_walls)


def unregister():
    """Unregister the floor creator operator."""
    bpy.utils.unregister_class(MESH_OT_create_floor_from_walls)


if __name__ == "__main__":
    register()
