import bpy
from bpy.types import PropertyGroup
from bpy.props import BoolProperty, FloatProperty, EnumProperty
from mathutils import Vector
import math


class SnappingSettings(PropertyGroup):
    """Settings for enhanced snapping."""

    enable_grid_snap: BoolProperty(
        name="Grid Snap",
        description="Snap to grid",
        default=True,
    )

    grid_size: FloatProperty(
        name="Grid Size",
        description="Grid spacing for snapping",
        default=0.1,
        min=0.001,
        max=10.0,
    )

    enable_angle_snap: BoolProperty(
        name="Angle Snap",
        description="Snap to angle increments",
        default=True,
    )

    angle_increment: FloatProperty(
        name="Angle Increment",
        description="Angle increment in degrees",
        default=15.0,
        min=1.0,
        max=90.0,
    )

    enable_length_snap: BoolProperty(
        name="Length Snap",
        description="Snap to length increments",
        default=False,
    )

    length_increment: FloatProperty(
        name="Length Increment",
        description="Length increment for snapping",
        default=1.0,
        min=0.1,
        max=10.0,
    )

    enable_perpendicular: BoolProperty(
        name="Perpendicular Snap",
        description="Snap perpendicular to existing walls",
        default=True,
    )

    enable_parallel: BoolProperty(
        name="Parallel Snap",
        description="Snap parallel to existing walls",
        default=True,
    )

    snap_threshold: FloatProperty(
        name="Snap Threshold",
        description="Distance threshold for snapping in degrees/units",
        default=5.0,
        min=0.1,
        max=45.0,
    )


def snap_to_grid(point, grid_size):
    """
    Snap a point to grid.

    Args:
        point: Vector with (x, y) coordinates
        grid_size: Size of grid cells

    Returns:
        Snapped Vector
    """
    snapped_x = round(point.x / grid_size) * grid_size
    snapped_y = round(point.y / grid_size) * grid_size
    return Vector((snapped_x, snapped_y))


def snap_angle(start_point, end_point, angle_increment):
    """
    Snap angle to nearest increment.

    Args:
        start_point: Vector start point
        end_point: Vector end point
        angle_increment: Angle increment in degrees

    Returns:
        New end point with snapped angle
    """
    direction = end_point - start_point
    length = direction.length

    if length < 0.001:
        return end_point

    # Calculate current angle
    current_angle = math.atan2(direction.y, direction.x)
    current_angle_deg = math.degrees(current_angle)

    # Snap to nearest increment
    snapped_angle_deg = round(current_angle_deg / angle_increment) * angle_increment
    snapped_angle_rad = math.radians(snapped_angle_deg)

    # Calculate new end point
    new_end = start_point + Vector((
        length * math.cos(snapped_angle_rad),
        length * math.sin(snapped_angle_rad)
    ))

    return new_end


def snap_length(start_point, end_point, length_increment):
    """
    Snap length to nearest increment.

    Args:
        start_point: Vector start point
        end_point: Vector end point
        length_increment: Length increment

    Returns:
        New end point with snapped length
    """
    direction = end_point - start_point
    length = direction.length

    if length < 0.001:
        return end_point

    # Snap length to increment
    snapped_length = round(length / length_increment) * length_increment

    # Calculate new end point
    normalized = direction.normalized()
    new_end = start_point + normalized * snapped_length

    return new_end


def find_perpendicular_snap(context, start_point, end_point, threshold_degrees=5.0):
    """
    Check if current wall is close to perpendicular with any existing wall.

    Args:
        context: Blender context
        start_point: Vector start point of current wall
        end_point: Vector end point of current wall
        threshold_degrees: Threshold for perpendicular detection

    Returns:
        Tuple of (snapped_end_point, reference_wall) or (None, None)
    """
    from . import wall_utils

    current_direction = end_point - start_point
    if current_direction.length < 0.001:
        return None, None

    current_angle = math.atan2(current_direction.y, current_direction.x)

    # Check all walls
    for wall in wall_utils.get_all_walls(context):
        wall_start = Vector(wall['wall_start'])
        wall_end = Vector(wall['wall_end'])
        wall_direction = wall_end - wall_start

        if wall_direction.length < 0.001:
            continue

        wall_angle = math.atan2(wall_direction.y, wall_direction.x)

        # Check if angles are perpendicular (90 degrees difference)
        angle_diff = abs(current_angle - wall_angle)
        angle_diff_deg = math.degrees(angle_diff)

        # Normalize to 0-180 range
        while angle_diff_deg > 180:
            angle_diff_deg -= 180

        # Check if close to 90 degrees
        if abs(angle_diff_deg - 90) < threshold_degrees:
            # Snap to exact perpendicular
            perpendicular_angle = wall_angle + math.pi / 2
            length = current_direction.length

            new_end = start_point + Vector((
                length * math.cos(perpendicular_angle),
                length * math.sin(perpendicular_angle)
            ))

            return new_end, wall

    return None, None


def find_parallel_snap(context, start_point, end_point, threshold_degrees=5.0):
    """
    Check if current wall is close to parallel with any existing wall.

    Args:
        context: Blender context
        start_point: Vector start point of current wall
        end_point: Vector end point of current wall
        threshold_degrees: Threshold for parallel detection

    Returns:
        Tuple of (snapped_end_point, reference_wall) or (None, None)
    """
    from . import wall_utils

    current_direction = end_point - start_point
    if current_direction.length < 0.001:
        return None, None

    current_angle = math.atan2(current_direction.y, current_direction.x)

    # Check all walls
    for wall in wall_utils.get_all_walls(context):
        wall_start = Vector(wall['wall_start'])
        wall_end = Vector(wall['wall_end'])
        wall_direction = wall_end - wall_start

        if wall_direction.length < 0.001:
            continue

        wall_angle = math.atan2(wall_direction.y, wall_direction.x)

        # Check if angles are parallel
        angle_diff = abs(current_angle - wall_angle)
        angle_diff_deg = math.degrees(angle_diff)

        # Normalize to 0-180 range
        while angle_diff_deg > 180:
            angle_diff_deg -= 180

        # Check if close to 0 or 180 degrees (parallel)
        if angle_diff_deg < threshold_degrees or abs(angle_diff_deg - 180) < threshold_degrees:
            # Snap to exact parallel
            length = current_direction.length

            new_end = start_point + Vector((
                length * math.cos(wall_angle),
                length * math.sin(wall_angle)
            ))

            return new_end, wall

    return None, None


def apply_snapping(context, start_point, end_point, settings):
    """
    Apply all enabled snapping modes to a point.

    Args:
        context: Blender context
        start_point: Vector start point
        end_point: Vector end point to snap
        settings: SnappingSettings

    Returns:
        Tuple of (snapped_point, snap_info_dict)
    """
    snapped = end_point.copy()
    snap_info = {
        'grid': False,
        'angle': False,
        'length': False,
        'perpendicular': False,
        'parallel': False,
        'reference_wall': None,
    }

    # Priority order: perpendicular/parallel > angle > length > grid

    # Check perpendicular snap first
    if settings.enable_perpendicular:
        perp_snap, ref_wall = find_perpendicular_snap(
            context, start_point, snapped, settings.snap_threshold
        )
        if perp_snap:
            snapped = perp_snap
            snap_info['perpendicular'] = True
            snap_info['reference_wall'] = ref_wall
            return snapped, snap_info

    # Check parallel snap
    if settings.enable_parallel:
        parallel_snap, ref_wall = find_parallel_snap(
            context, start_point, snapped, settings.snap_threshold
        )
        if parallel_snap:
            snapped = parallel_snap
            snap_info['parallel'] = True
            snap_info['reference_wall'] = ref_wall
            return snapped, snap_info

    # Apply angle snap
    if settings.enable_angle_snap:
        snapped = snap_angle(start_point, snapped, settings.angle_increment)
        snap_info['angle'] = True

    # Apply length snap
    if settings.enable_length_snap:
        snapped = snap_length(start_point, snapped, settings.length_increment)
        snap_info['length'] = True

    # Apply grid snap to the final point
    if settings.enable_grid_snap:
        snapped = snap_to_grid(snapped, settings.grid_size)
        snap_info['grid'] = True

    return snapped, snap_info


def register():
    """Register snapping settings."""
    bpy.utils.register_class(SnappingSettings)
    bpy.types.Scene.wall_snapping = bpy.props.PointerProperty(type=SnappingSettings)


def unregister():
    """Unregister snapping settings."""
    del bpy.types.Scene.wall_snapping
    bpy.utils.unregister_class(SnappingSettings)


if __name__ == "__main__":
    register()
