import bpy
import bmesh
from mathutils import Vector
import math


def create_wall_mesh(start_point, end_point, height, thickness, floor_z):
    """
    Create a wall mesh between two points.

    Args:
        start_point: Vector with (x, y) coordinates
        end_point: Vector with (x, y) coordinates
        height: Wall height
        thickness: Wall thickness
        floor_z: Z coordinate of the floor

    Returns:
        Created mesh object
    """
    # Calculate wall direction
    direction = (end_point - start_point).normalized()
    perpendicular = Vector((-direction.y, direction.x, 0))

    # Calculate the four corners of the wall base
    half_thickness = thickness / 2
    p1 = Vector((start_point.x, start_point.y, floor_z)) + perpendicular * half_thickness
    p2 = Vector((start_point.x, start_point.y, floor_z)) - perpendicular * half_thickness
    p3 = Vector((end_point.x, end_point.y, floor_z)) - perpendicular * half_thickness
    p4 = Vector((end_point.x, end_point.y, floor_z)) + perpendicular * half_thickness

    # Create top corners
    p5 = p1 + Vector((0, 0, height))
    p6 = p2 + Vector((0, 0, height))
    p7 = p3 + Vector((0, 0, height))
    p8 = p4 + Vector((0, 0, height))

    # Create mesh
    mesh = bpy.data.meshes.new("Wall")
    bm = bmesh.new()

    # Create vertices
    verts = [bm.verts.new(p) for p in [p1, p2, p3, p4, p5, p6, p7, p8]]
    bm.verts.ensure_lookup_table()

    # Create faces
    faces = [
        [verts[0], verts[1], verts[2], verts[3]],  # Bottom
        [verts[4], verts[5], verts[6], verts[7]],  # Top
        [verts[0], verts[1], verts[5], verts[4]],  # Start end
        [verts[2], verts[3], verts[7], verts[6]],  # End end
        [verts[0], verts[3], verts[7], verts[4]],  # Side 1
        [verts[1], verts[2], verts[6], verts[5]],  # Side 2
    ]

    for face_verts in faces:
        bm.faces.new(face_verts)

    bm.to_mesh(mesh)
    bm.free()

    # Create object
    obj = bpy.data.objects.new("Wall", mesh)

    # Store wall metadata
    obj['is_wall'] = True
    obj['wall_start'] = (start_point.x, start_point.y)
    obj['wall_end'] = (end_point.x, end_point.y)
    obj['wall_height'] = height
    obj['wall_thickness'] = thickness
    obj['wall_floor_z'] = floor_z

    return obj


def get_wall_collection(context):
    """Get or create the wall collection."""
    collection_name = "Walls"

    if collection_name in bpy.data.collections:
        return bpy.data.collections[collection_name]

    # Create new collection
    collection = bpy.data.collections.new(collection_name)
    context.scene.collection.children.link(collection)
    return collection


def calculate_wall_length(start_point, end_point):
    """Calculate the length of a wall between two points."""
    return (end_point - start_point).length


def calculate_wall_angle(start_point, end_point):
    """Calculate the angle of a wall in degrees."""
    direction = end_point - start_point
    angle = math.atan2(direction.y, direction.x)
    return math.degrees(angle)


def find_nearby_wall_endpoint(context, location, threshold=0.5):
    """
    Find a nearby wall endpoint within the threshold distance.

    Args:
        context: Blender context
        location: Vector with (x, y) coordinates to search near
        threshold: Maximum distance to consider "nearby"

    Returns:
        Tuple of (wall_object, endpoint_location, is_start) or (None, None, None)
    """
    nearest_endpoint = None
    nearest_distance = threshold
    nearest_wall = None
    is_start_point = False

    for obj in context.scene.objects:
        if obj.get('is_wall'):
            start = Vector(obj['wall_start'])
            end = Vector(obj['wall_end'])

            # Check distance to start point
            dist_to_start = (Vector((location.x, location.y)) - start).length
            if dist_to_start < nearest_distance:
                nearest_distance = dist_to_start
                nearest_endpoint = start
                nearest_wall = obj
                is_start_point = True

            # Check distance to end point
            dist_to_end = (Vector((location.x, location.y)) - end).length
            if dist_to_end < nearest_distance:
                nearest_distance = dist_to_end
                nearest_endpoint = end
                nearest_wall = obj
                is_start_point = False

    if nearest_endpoint:
        return nearest_wall, nearest_endpoint, is_start_point

    return None, None, None


def is_wall(obj):
    """Check if an object is a wall."""
    return obj and obj.get('is_wall', False)


def get_all_walls(context):
    """Get all wall objects in the scene."""
    return [obj for obj in context.scene.objects if is_wall(obj)]
