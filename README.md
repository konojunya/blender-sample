# blender-sample

![screenshot](screenshot.png)

![apple](renders/apple.png)

Minimal Blender project driven by Python scripts.

The repo treats Python as the source of truth. `main.blend` exists as a stable project file for opening in Blender, but geometry is recreated from scripts so the scene setup stays reproducible.

## Requirements

- macOS
- Blender 5.1.0 installed at `/Applications/Blender.app`

## Project Layout

- `main.blend`: base scene for opening in Blender
- `scripts/setup_scene.py`: rebuilds the base scene with camera and light only
- `scripts/create_square.py`: creates a square mesh in a dedicated collection
- `scripts/create_apple.py`: creates a parameterized apple model with a glossy body, stem, and optional leaf
- `scripts/render_apple.py`: renders the current apple scene to a PNG for `make apple`

## Open In Blender

1. Open `main.blend` in Blender.
2. Switch to the `Scripting` workspace.
3. Open the script you want to try, such as `scripts/create_square.py` or `scripts/create_apple.py`.
4. Press `Run Script`.

Expected result:

- A collection named `Generated Shapes` appears in the Outliner.
- An object named `Square` appears in that collection.
- The square is centered on the origin on the XY plane.
- Re-running the script replaces the previous `Square` instead of creating duplicates.
- Existing camera and light stay in the scene.

## CLI Usage

Run the square generator against the tracked Blender project:

```sh
cd /path/to/blender-sample

/Applications/Blender.app/Contents/MacOS/Blender \
  "$(pwd)/main.blend" \
  --python "$(pwd)/scripts/create_square.py"
```

If you want the generated square saved into `main.blend`, add `--background` and save from the script or from the Blender UI afterward. For the current workflow, the script is mainly for interactive verification in the GUI.

Run the apple generator against the tracked Blender project:

```sh
cd /path/to/blender-sample

/Applications/Blender.app/Contents/MacOS/Blender \
  "$(pwd)/main.blend" \
  --python "$(pwd)/scripts/create_apple.py"
```

Render the apple to a PNG:

```sh
cd /path/to/blender-sample
make apple
```

That writes `renders/apple.png`.
The final render uses Cycles so the top cavity and specular highlights read more clearly.

Expected apple result:

- A collection named `Generated Fruit` appears in the Outliner.
- `AppleBody`, `AppleStem`, and `AppleLeaf` appear in that collection.
- `AppleBody` has a glossier red skin with a warm bottom tint and small bright speckles.
- `AppleStem` is shorter and sits in a deeper top dimple.
- `AppleLeaf` is enabled by default and sits more visibly off to the side of the stem.
- The camera is repositioned to a front-right angle so the leaf reads on the right side of the frame.
- A small three-light rig is rebuilt so the top cavity reads with more shadow and shape.
- Re-running the script replaces the previous apple parts instead of creating duplicates.

## Apple Parameters

`scripts/create_apple.py` defines an `APPLE_CONFIG` object near the top of the file. Edit that block to change the generated apple without touching the mesh functions.

- `body.radius` and `body.height_scale`: overall apple size and vertical squash/stretch
- `body.shoulder_boost` and `body.top_dimple_depth`: the roundness of the shoulder and the depth of the top cavity
- `body.base_color`, `body.bottom_color`, `body.speckle_color`: the main apple skin colors
- `stem.length`, `stem.base_radius`, `stem.tip_radius`, `stem.top_height_ratio`: stem proportions and how deep it sits
- `leaf.enabled`: turn the leaf on or off
- `leaf.length`, `leaf.width`, `leaf.curve_height`, `leaf.thickness`: leaf size and shape
- `leaf.offset` and `leaf.rotation_degrees`: where the leaf sits relative to the stem
- `CAMERA_CONFIG`: camera position, look target, and lens used to frame the apple
- `LIGHT_RIG` and `WORLD_CONFIG`: the area lights and background used to reveal the apple shape

## Rebuild The Base Scene

`main.blend` is included in the repo, but you can regenerate it from factory defaults:

```sh
cd /path/to/blender-sample

/Applications/Blender.app/Contents/MacOS/Blender \
  --background \
  --factory-startup \
  --python "$(pwd)/scripts/setup_scene.py"
```

That script removes the default cube, keeps the default camera and light, and saves the result back to `main.blend`.

## Next Step

After this milestone, the next improvement is supporting multiple apple presets or optional CLI overrides so different fruit variations can be generated from the same script.
