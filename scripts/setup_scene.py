import bpy
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
OUTPUT_BLEND = ROOT / "main.blend"


def remove_default_cube() -> None:
    cube = bpy.data.objects.get("Cube")
    if cube is None:
        return

    bpy.data.objects.remove(cube, do_unlink=True)

    cube_mesh = bpy.data.meshes.get("Cube")
    if cube_mesh is not None and cube_mesh.users == 0:
        bpy.data.meshes.remove(cube_mesh)


def main() -> None:
    remove_default_cube()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    print(f"Saved base scene to {OUTPUT_BLEND}")


if __name__ == "__main__":
    main()
