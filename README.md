# Blender Wall Creator

A Blender plugin for creating architectural walls and floors interactively in the 3D viewport.

## Features

- **Interactive Wall Placement**: Click to place walls with visual preview
- **Continuous Drawing Mode**: Draw multiple connected walls without stopping - perfect for tracing blueprints
- **Enhanced Snapping System**:
  - Grid snapping with configurable spacing
  - Angle constraints (snap to 15°, 30°, 45°, 90° increments)
  - Length snapping to standard increments
  - Automatic perpendicular/parallel alignment to existing walls
  - Endpoint snapping to connect walls precisely
- **Smart Visual Feedback**: Color-coded preview lines show active snap mode
  - Green: Normal
  - Yellow: Angle snap
  - Magenta: Perpendicular to existing wall
  - Cyan: Parallel to existing wall
  - Orange: Endpoint snap
- **Undo While Drawing**: Press Ctrl+Z to remove the last wall segment without exiting drawing mode
- **Floor Reference System**: Set a reference plane to define the base Z-coordinate for all walls
- **Live Parameter Editing**: Edit wall coordinates, length, angle, height, and thickness in real-time
- **Floor Generation**: Create floor planes from selected walls
- **Organized Collections**: Walls are automatically managed in a dedicated collection
- **View Lock**: Lock the viewport to orthographic top view for precise placement

## Installation

1. Download or clone this repository
2. In Blender, go to `Edit > Preferences > Add-ons`
3. Click `Install...` and select the `blender_wall_creator` folder (or zip file)
4. Enable the addon by checking the box next to "Add Mesh: Wall Creator"

## Usage

### Setting the Floor Reference

1. Create or select a plane mesh that represents your floor level
2. Open the Wall Creator panel in the 3D Viewport sidebar (press `N` to toggle)
3. Click "Set Floor Reference" to define the Z-coordinate for wall placement

### Creating Walls Interactively

**Single Wall Mode:**
1. In the Wall Creator panel, click "Add Wall (Interactive)"
2. Click in the top orthographic view to set the start point
3. Move the mouse to see a live preview of the wall
4. Click again to set the end point and create the wall
5. The wall will automatically snap to existing wall endpoints when nearby

**Continuous Drawing Mode (Recommended for blueprints):**
1. Click "Continuous Mode" in the Wall Creator panel
2. Click to place the first point
3. Click to place subsequent points - walls are created automatically
4. Press **Space** to finish drawing
5. Press **Ctrl+Z** to undo the last wall segment
6. Press **ESC** or right-click to cancel

The continuous mode keeps all snapping features active, making it easy to trace complex floor plans quickly.

### Editing Wall Properties

When a wall is selected, the Wall Creator panel shows editable properties:
- **Start/End Coordinates**: X and Y positions of wall endpoints
- **Length**: Distance between start and end points
- **Angle**: Orientation in degrees
- **Height**: Vertical height of the wall
- **Thickness**: Wall thickness

All properties update the wall mesh in real-time when changed.

### Configuring Snapping

The Wall Creator panel includes a "Snapping Settings" section with these options:

- **Grid Snap**: Snap points to a grid (configurable size, default 0.5m)
- **Angle Snap**: Constrain angles to increments (default 15°)
- **Length Snap**: Snap wall lengths to increments (default 1.0m)
- **Perpendicular**: Automatically align perpendicular to nearby walls
- **Parallel**: Automatically align parallel to nearby walls
- **Threshold**: Sensitivity for perpendicular/parallel detection (default 5°)

Enable/disable any combination of snapping modes to suit your workflow. The snapping priority is:
1. Endpoint snap (orange)
2. Perpendicular/Parallel (magenta/cyan)
3. Angle snap (yellow)
4. Length snap
5. Grid snap

### Creating Floors

1. Select 3 or more walls that form an enclosed space
2. Click "Create Floor from Walls" in the Wall Creator panel
3. A floor plane will be generated using the convex hull of wall endpoints

### Locking the View

Click "Lock to Top Ortho View" to lock the viewport to orthographic top view, preventing accidental rotation.

## Requirements

- Blender 4.4 or higher

## Project Structure

- `__init__.py`: Plugin metadata and registration
- `wall_operator.py`: Basic wall operator
- `interactive_wall.py`: Interactive single wall placement with preview
- `interactive_wall_continuous.py`: Continuous multi-wall drawing mode
- `snapping_utils.py`: Enhanced snapping system (grid, angle, perpendicular, parallel)
- `wall_utils.py`: Utility functions for wall creation and management
- `floor_reference.py`: Floor reference plane management
- `floor_creator.py`: Floor generation from walls
- `wall_panel.py`: UI panel and property editors

## Tips for Blueprint Tracing

1. **Set up your view first**: Use "Lock to Top Ortho View" before starting
2. **Configure snapping**: Enable Grid Snap (0.5m) and Angle Snap (15°) for most blueprints
3. **Use Continuous Mode**: Much faster than single wall mode for complex floor plans
4. **Let perpendicular/parallel snap help**: These automatically align walls to existing geometry
5. **Undo freely**: Ctrl+Z works while drawing to fix mistakes without starting over
6. **Watch the colors**: Preview line colors tell you which snap mode is active

## License

MIT License
