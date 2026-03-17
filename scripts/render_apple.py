import os
from pathlib import Path

import bpy


DEFAULT_RENDER_PATH = Path(__file__).resolve().parent.parent / "renders" / "apple.png"
OUTPUT_PATH = Path(os.environ.get("APPLE_RENDER_PATH", DEFAULT_RENDER_PATH)).resolve()


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.filepath = str(OUTPUT_PATH)

    bpy.ops.render.render(write_still=True)
    print(f"Rendered apple image to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
