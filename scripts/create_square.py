import bpy


COLLECTION_NAME = "Generated Shapes"
OBJECT_NAME = "Square"
MESH_NAME = "SquareMesh"
HALF_SIZE = 1.0


def ensure_collection(name: str) -> bpy.types.Collection:
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)

    if collection.name not in bpy.context.scene.collection.children.keys():
        bpy.context.scene.collection.children.link(collection)
    return collection


def unlink_object_from_all_collections(obj: bpy.types.Object) -> None:
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)


def remove_existing_object(name: str) -> None:
    existing = bpy.data.objects.get(name)
    if existing is None:
        return

    mesh = existing.data if isinstance(existing.data, bpy.types.Mesh) else None
    unlink_object_from_all_collections(existing)
    bpy.data.objects.remove(existing)

    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def build_square_mesh() -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(MESH_NAME)
    vertices = [
        (-HALF_SIZE, -HALF_SIZE, 0.0),
        (HALF_SIZE, -HALF_SIZE, 0.0),
        (HALF_SIZE, HALF_SIZE, 0.0),
        (-HALF_SIZE, HALF_SIZE, 0.0),
    ]
    faces = [(0, 1, 2, 3)]
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    return mesh


def create_square() -> bpy.types.Object:
    collection = ensure_collection(COLLECTION_NAME)
    remove_existing_object(OBJECT_NAME)

    mesh = build_square_mesh()
    square = bpy.data.objects.new(OBJECT_NAME, mesh)
    collection.objects.link(square)

    square.location = (0.0, 0.0, 0.0)
    square.rotation_euler = (0.0, 0.0, 0.0)
    return square


def main() -> None:
    square = create_square()
    for obj in bpy.context.scene.objects:
        obj.select_set(False)
    bpy.context.view_layer.objects.active = square
    square.select_set(True)
    print(f"Created {square.name} in collection '{COLLECTION_NAME}'")


if __name__ == "__main__":
    main()
