import math
from dataclasses import dataclass, field

import bmesh
import bpy
import mathutils


Color = tuple[float, float, float, float]
Vector3 = tuple[float, float, float]

COLLECTION_NAME = "Generated Fruit"

BODY_OBJECT_NAME = "AppleBody"
BODY_MESH_NAME = "AppleBodyMesh"
BODY_MATERIAL_NAME = "AppleSkin"

STEM_OBJECT_NAME = "AppleStem"
STEM_MESH_NAME = "AppleStemMesh"
STEM_MATERIAL_NAME = "AppleStemMaterial"

LEAF_OBJECT_NAME = "AppleLeaf"
LEAF_MESH_NAME = "AppleLeafMesh"
LEAF_MATERIAL_NAME = "AppleLeafMaterial"

STUDIO_COLLECTION_NAME = "Studio Setup"
FLOOR_OBJECT_NAME = "StudioFloor"
FLOOR_MESH_NAME = "StudioFloorMesh"
FLOOR_MATERIAL_NAME = "StudioFloorMaterial"


@dataclass(frozen=True)
class BodySettings:
    radius: float = 1.0
    height_scale: float = 1.04
    shoulder_boost: float = 0.05
    top_dimple_depth: float = 0.31
    top_inner_pinch: float = 0.12
    cavity_rim_height: float = 0.065
    waist_softening: float = 0.015
    bottom_rounding: float = 0.05
    base_color: Color = (0.76, 0.05, 0.09, 1.0)
    bottom_color: Color = (0.94, 0.72, 0.30, 1.0)
    speckle_color: Color = (0.98, 0.86, 0.50, 1.0)
    cavity_shadow_color: Color = (0.34, 0.10, 0.06, 1.0)
    roughness: float = 0.26
    clearcoat: float = 0.18
    subdivision_levels: int = 2


@dataclass(frozen=True)
class StemSettings:
    length: float = 0.38
    base_radius: float = 0.065
    tip_radius: float = 0.032
    top_height_ratio: float = 0.70
    rotation_degrees: Vector3 = (7.0, -4.0, 10.0)
    color: Color = (0.42, 0.24, 0.10, 1.0)
    roughness: float = 0.62


@dataclass(frozen=True)
class LeafSettings:
    enabled: bool = True
    length: float = 0.56
    width: float = 0.24
    curve_height: float = 0.08
    thickness: float = 0.022
    offset: Vector3 = (0.28, -0.01, 0.12)
    rotation_degrees: Vector3 = (52.0, -18.0, -58.0)
    color: Color = (0.30, 0.64, 0.16, 1.0)
    roughness: float = 0.46
    subdivision_levels: int = 2


@dataclass(frozen=True)
class AppleConfig:
    body: BodySettings = field(default_factory=BodySettings)
    stem: StemSettings = field(default_factory=StemSettings)
    leaf: LeafSettings = field(default_factory=LeafSettings)


@dataclass(frozen=True)
class CameraSettings:
    location: Vector3 = (2.6, -7.8, 2.25)
    target: Vector3 = (-0.02, 0.0, 0.34)
    lens: float = 78.0


@dataclass(frozen=True)
class AreaLightSettings:
    name: str
    location: Vector3
    target: Vector3
    energy: float
    size: float
    color: Color


@dataclass(frozen=True)
class WorldSettings:
    color: Color = (1.0, 1.0, 1.0, 1.0)
    strength: float = 0.12


@dataclass(frozen=True)
class FloorSettings:
    width: float = 18.0
    floor_depth: float = 10.0
    curve_start_y: float = 1.6
    curve_radius: float = 2.6
    wall_height: float = 12.0
    curve_segments: int = 10
    roughness: float = 0.88
    color: Color = (0.965, 0.965, 0.965, 1.0)
    z_margin: float = 0.02


LIGHT_RIG = (
    AreaLightSettings(
        name="AppleKeyLight",
        location=(-3.0, -4.2, 5.9),
        target=(0.0, 0.0, 0.86),
        energy=1050.0,
        size=1.5,
        color=(1.00, 0.96, 0.92, 1.0),
    ),
    AreaLightSettings(
        name="AppleFillLight",
        location=(5.8, -2.2, 2.8),
        target=(0.0, 0.0, 0.38),
        energy=120.0,
        size=4.8,
        color=(0.84, 0.90, 1.00, 1.0),
    ),
    AreaLightSettings(
        name="AppleRimLight",
        location=(1.2, 4.8, 4.2),
        target=(0.0, 0.0, 0.90),
        energy=180.0,
        size=1.8,
        color=(0.98, 0.98, 1.00, 1.0),
    ),
)
WORLD_CONFIG = WorldSettings()
FLOOR_CONFIG = FloorSettings()


# Edit APPLE_CONFIG to tune the look of the apple.
APPLE_CONFIG = AppleConfig()
CAMERA_CONFIG = CameraSettings()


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


def ensure_material(name: str) -> bpy.types.Material:
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name=name)

    if material.node_tree is None:
        raise RuntimeError(f"Material '{name}' does not have a node tree")
    return material


def reset_material_nodes(material: bpy.types.Material) -> tuple[bpy.types.Nodes, bpy.types.NodeLinks]:
    node_tree = material.node_tree
    if node_tree is None:
        raise RuntimeError(f"Material '{material.name}' does not have a node tree")

    nodes = node_tree.nodes
    links = node_tree.links
    nodes.clear()
    return nodes, links


def assign_material(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    if not isinstance(obj.data, bpy.types.Mesh):
        return

    obj.data.materials.clear()
    obj.data.materials.append(material)


def shade_smooth(mesh: bpy.types.Mesh) -> None:
    for polygon in mesh.polygons:
        polygon.use_smooth = True


def validate_config(config: AppleConfig) -> None:
    numeric_values = {
        "body.radius": config.body.radius,
        "body.height_scale": config.body.height_scale,
        "stem.length": config.stem.length,
        "stem.base_radius": config.stem.base_radius,
        "stem.tip_radius": config.stem.tip_radius,
        "leaf.length": config.leaf.length,
        "leaf.width": config.leaf.width,
        "leaf.curve_height": config.leaf.curve_height,
        "leaf.thickness": config.leaf.thickness,
    }

    for label, value in numeric_values.items():
        if value <= 0:
            raise ValueError(f"{label} must be greater than 0, got {value}")


def rotation_to_radians(rotation_degrees: Vector3) -> Vector3:
    return tuple(math.radians(value) for value in rotation_degrees)


def aim_object_at(obj: bpy.types.Object, target: Vector3) -> None:
    direction = mathutils.Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_camera(settings: CameraSettings) -> None:
    camera = bpy.data.objects.get("Camera")
    if camera is None or not isinstance(camera.data, bpy.types.Camera):
        raise RuntimeError("Camera object was not found in the scene")

    camera.location = settings.location
    aim_object_at(camera, settings.target)
    camera.data.lens = settings.lens
    bpy.context.scene.camera = camera


def ensure_area_light(settings: AreaLightSettings) -> bpy.types.Object:
    light_object = bpy.data.objects.get(settings.name)
    if light_object is None or not isinstance(light_object.data, bpy.types.Light):
        light_data = bpy.data.lights.new(name=settings.name, type="AREA")
        light_object = bpy.data.objects.new(settings.name, light_data)
        bpy.context.scene.collection.objects.link(light_object)

    light_data = light_object.data
    light_data.type = "AREA"
    light_data.energy = settings.energy
    light_data.color = settings.color[:3]
    light_data.shape = "DISK"
    light_data.size = settings.size

    light_object.location = settings.location
    aim_object_at(light_object, settings.target)
    return light_object


def build_floor_mesh(settings: FloorSettings) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(FLOOR_MESH_NAME)
    half_width = settings.width * 0.5

    profile = [(-settings.floor_depth, 0.0), (settings.curve_start_y, 0.0)]
    for step in range(1, settings.curve_segments + 1):
        angle = (-math.pi * 0.5) + ((math.pi * 0.5) * step / settings.curve_segments)
        y = settings.curve_start_y + (math.cos(angle) * settings.curve_radius)
        z = settings.curve_radius + (math.sin(angle) * settings.curve_radius)
        profile.append((y, z))

    wall_y = settings.curve_start_y + settings.curve_radius
    profile.append((wall_y, settings.wall_height))

    vertices = []
    for y, z in profile:
        vertices.append((-half_width, y, z))
        vertices.append((half_width, y, z))

    faces = []
    for index in range(len(profile) - 1):
        left = index * 2
        right = left + 1
        next_left = left + 2
        next_right = right + 2
        faces.append((left, right, next_right, next_left))

    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    return mesh


def configure_world(settings: WorldSettings) -> None:
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")

    node_tree = scene.world.node_tree
    if node_tree is None:
        raise RuntimeError("World node tree is not available")

    background = node_tree.nodes.get("Background")
    if background is None:
        raise RuntimeError("Background node is not available in the world shader")

    background.inputs["Color"].default_value = settings.color
    background.inputs["Strength"].default_value = settings.strength


def configure_render_engine() -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.use_shadows = True
    scene.eevee.use_raytracing = True
    scene.eevee.shadow_resolution_scale = 2.0


def create_studio_floor(body: bpy.types.Object, settings: FloorSettings) -> bpy.types.Object:
    studio_collection = ensure_collection(STUDIO_COLLECTION_NAME)
    remove_existing_object(FLOOR_OBJECT_NAME)

    mesh = build_floor_mesh(settings)
    floor = bpy.data.objects.new(FLOOR_OBJECT_NAME, mesh)
    studio_collection.objects.link(floor)

    bpy.context.view_layer.update()
    floor.location = (
        0.0,
        0.0,
        body.location.z - (body.dimensions.z * 0.5) - settings.z_margin,
    )

    material = create_simple_material(FLOOR_MATERIAL_NAME, settings.color, settings.roughness)
    assign_material(floor, material)
    return floor


def configure_lighting() -> None:
    default_light = bpy.data.objects.get("Light")
    if default_light is not None and isinstance(default_light.data, bpy.types.Light):
        bpy.data.objects.remove(default_light, do_unlink=True)

    for light_settings in LIGHT_RIG:
        ensure_area_light(light_settings)

    configure_world(WORLD_CONFIG)
    configure_render_engine()


def configure_color_ramp(
    ramp: bpy.types.ColorRamp, stops: list[tuple[float, Color]]
) -> None:
    while len(ramp.elements) > 1:
        ramp.elements.remove(ramp.elements[-1])

    base = ramp.elements[0]
    base.position, base.color = stops[0]

    for position, color in stops[1:]:
        element = ramp.elements.new(position)
        element.color = color


def create_simple_material(
    name: str, color: Color, roughness: float
) -> bpy.types.Material:
    material = ensure_material(name)
    nodes, links = reset_material_nodes(material)

    output = nodes.new(type="ShaderNodeOutputMaterial")
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")

    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Specular IOR Level"].default_value = 0.45

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return material


def create_apple_skin_material(settings: BodySettings) -> bpy.types.Material:
    material = ensure_material(BODY_MATERIAL_NAME)
    nodes, links = reset_material_nodes(material)

    output = nodes.new(type="ShaderNodeOutputMaterial")
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    geometry = nodes.new(type="ShaderNodeNewGeometry")
    separate_position = nodes.new(type="ShaderNodeSeparateXYZ")
    combine_radial = nodes.new(type="ShaderNodeCombineXYZ")
    map_range = nodes.new(type="ShaderNodeMapRange")
    gradient_ramp = nodes.new(type="ShaderNodeValToRGB")
    radial_length = nodes.new(type="ShaderNodeVectorMath")
    radial_ramp = nodes.new(type="ShaderNodeMapRange")
    top_ramp = nodes.new(type="ShaderNodeMapRange")
    cavity_mask = nodes.new(type="ShaderNodeMath")
    cavity_mix = nodes.new(type="ShaderNodeMixRGB")
    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    mapping = nodes.new(type="ShaderNodeMapping")
    mottled_noise = nodes.new(type="ShaderNodeTexNoise")
    mottled_ramp = nodes.new(type="ShaderNodeValToRGB")
    blush_mix = nodes.new(type="ShaderNodeMixRGB")
    speckle_noise = nodes.new(type="ShaderNodeTexNoise")
    speckle_ramp = nodes.new(type="ShaderNodeValToRGB")
    speckle_mix = nodes.new(type="ShaderNodeMixRGB")
    bump_noise = nodes.new(type="ShaderNodeTexNoise")
    bump = nodes.new(type="ShaderNodeBump")

    map_range.clamp = True
    map_range.inputs["From Min"].default_value = -settings.radius * settings.height_scale
    map_range.inputs["From Max"].default_value = settings.radius * settings.height_scale
    map_range.inputs["To Min"].default_value = 0.0
    map_range.inputs["To Max"].default_value = 1.0
    radial_length.operation = "LENGTH"
    radial_ramp.clamp = True
    radial_ramp.inputs["From Min"].default_value = 0.0
    radial_ramp.inputs["From Max"].default_value = settings.radius * 0.55
    radial_ramp.inputs["To Min"].default_value = 1.0
    radial_ramp.inputs["To Max"].default_value = 0.0
    top_ramp.clamp = True
    top_ramp.inputs["From Min"].default_value = settings.radius * settings.height_scale * 0.38
    top_ramp.inputs["From Max"].default_value = settings.radius * settings.height_scale * 0.98
    top_ramp.inputs["To Min"].default_value = 0.0
    top_ramp.inputs["To Max"].default_value = 1.0
    cavity_mask.operation = "MULTIPLY"
    cavity_mix.blend_type = "MIX"
    cavity_mix.inputs["Color2"].default_value = settings.cavity_shadow_color

    configure_color_ramp(
        gradient_ramp.color_ramp,
        [
            (0.00, settings.bottom_color),
            (0.20, (0.98, 0.48, 0.18, 1.0)),
            (0.42, settings.base_color),
            (1.00, (0.60, 0.03, 0.08, 1.0)),
        ],
    )

    mapping.inputs["Scale"].default_value = (3.0, 3.0, 3.0)

    mottled_noise.inputs["Scale"].default_value = 5.5
    mottled_noise.inputs["Detail"].default_value = 10.0
    mottled_noise.inputs["Roughness"].default_value = 0.55
    configure_color_ramp(
        mottled_ramp.color_ramp,
        [
            (0.30, (0.00, 0.00, 0.00, 1.0)),
            (0.72, (0.56, 0.16, 0.12, 1.0)),
            (1.00, (0.88, 0.42, 0.38, 1.0)),
        ],
    )

    blush_mix.blend_type = "SOFT_LIGHT"
    blush_mix.inputs["Fac"].default_value = 0.24

    speckle_noise.inputs["Scale"].default_value = 42.0
    speckle_noise.inputs["Detail"].default_value = 2.0
    speckle_noise.inputs["Roughness"].default_value = 0.35
    configure_color_ramp(
        speckle_ramp.color_ramp,
        [
            (0.77, (0.00, 0.00, 0.00, 1.0)),
            (0.84, (0.35, 0.25, 0.05, 1.0)),
            (0.90, settings.speckle_color),
            (1.00, settings.speckle_color),
        ],
    )

    speckle_mix.blend_type = "SCREEN"
    speckle_mix.inputs["Fac"].default_value = 0.20

    bump_noise.inputs["Scale"].default_value = 16.0
    bump_noise.inputs["Detail"].default_value = 7.0
    bump_noise.inputs["Roughness"].default_value = 0.48
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.04

    principled.inputs["Roughness"].default_value = settings.roughness
    principled.inputs["Coat Weight"].default_value = settings.clearcoat
    principled.inputs["Coat Roughness"].default_value = 0.12
    principled.inputs["Specular IOR Level"].default_value = 0.50

    links.new(geometry.outputs["Position"], separate_position.inputs["Vector"])
    links.new(separate_position.outputs["Z"], map_range.inputs["Value"])
    links.new(map_range.outputs["Result"], gradient_ramp.inputs["Fac"])
    links.new(separate_position.outputs["X"], combine_radial.inputs["X"])
    links.new(separate_position.outputs["Y"], combine_radial.inputs["Y"])
    links.new(combine_radial.outputs["Vector"], radial_length.inputs[0])
    links.new(radial_length.outputs["Value"], radial_ramp.inputs["Value"])
    links.new(separate_position.outputs["Z"], top_ramp.inputs["Value"])
    links.new(top_ramp.outputs["Result"], cavity_mask.inputs[0])
    links.new(radial_ramp.outputs["Result"], cavity_mask.inputs[1])

    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], mottled_noise.inputs["Vector"])
    links.new(mottled_noise.outputs["Fac"], mottled_ramp.inputs["Fac"])
    links.new(gradient_ramp.outputs["Color"], blush_mix.inputs["Color1"])
    links.new(mottled_ramp.outputs["Color"], blush_mix.inputs["Color2"])

    links.new(mapping.outputs["Vector"], speckle_noise.inputs["Vector"])
    links.new(speckle_noise.outputs["Fac"], speckle_ramp.inputs["Fac"])
    links.new(blush_mix.outputs["Color"], speckle_mix.inputs["Color1"])
    links.new(speckle_ramp.outputs["Color"], speckle_mix.inputs["Color2"])
    links.new(speckle_mix.outputs["Color"], cavity_mix.inputs["Color1"])
    links.new(cavity_mask.outputs["Value"], cavity_mix.inputs["Fac"])

    links.new(mapping.outputs["Vector"], bump_noise.inputs["Vector"])
    links.new(bump_noise.outputs["Fac"], bump.inputs["Height"])
    links.new(cavity_mix.outputs["Color"], principled.inputs["Base Color"])
    links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return material


def build_apple_body_mesh(settings: BodySettings) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(BODY_MESH_NAME)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=settings.radius)

    for vert in bm.verts:
        x, y, z = vert.co
        normalized_z = z / settings.radius
        normalized_radial = math.hypot(x, y) / settings.radius

        shoulder = settings.shoulder_boost * math.exp(-((normalized_z - 0.04) / 0.62) ** 2)
        top_taper = 0.06 * math.exp(-((normalized_z - 0.90) / 0.26) ** 2)
        bottom_taper = 0.03 * math.exp(-((normalized_z + 0.98) / 0.30) ** 2)
        radial_scale = 1.0 + shoulder - top_taper - bottom_taper

        top_pinch = (
            settings.top_inner_pinch
            * math.exp(-((normalized_z - 0.84) / 0.18) ** 2)
            * math.exp(-(normalized_radial / 0.48) ** 2)
        )
        radial_scale *= 1.0 - top_pinch

        x *= radial_scale
        y *= radial_scale

        top_dimple = (
            settings.top_dimple_depth
            * settings.radius
            * math.exp(-((normalized_z - 0.88) / 0.21) ** 2)
            * math.exp(-(normalized_radial / 0.37) ** 2)
        )
        cavity_rim = (
            settings.cavity_rim_height
            * settings.radius
            * math.exp(-((normalized_z - 0.82) / 0.14) ** 2)
            * math.exp(-((normalized_radial - 0.28) / 0.10) ** 2)
        )
        waist = (
            settings.waist_softening
            * settings.radius
            * math.exp(-((normalized_z - 0.04) / 0.80) ** 2)
        )
        bottom_rounding = (
            settings.bottom_rounding
            * settings.radius
            * math.exp(-((normalized_z + 1.00) / 0.24) ** 2)
            * math.exp(-(normalized_radial / 0.62) ** 2)
        )

        vert.co.x = x
        vert.co.y = y
        vert.co.z = (z - top_dimple + cavity_rim - waist + bottom_rounding) * settings.height_scale

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def build_stem_mesh(settings: StemSettings) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(STEM_MESH_NAME)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=18,
        radius1=settings.base_radius,
        radius2=settings.tip_radius,
        depth=settings.length,
    )
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, settings.length * 0.5))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def build_leaf_mesh(settings: LeafSettings) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(LEAF_MESH_NAME)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=10, y_segments=16, size=1.0)

    for vert in bm.verts:
        normalized_x = vert.co.x
        normalized_y = vert.co.y
        longitudinal = (normalized_y + 1.0) * 0.5
        width_profile = 0.18 + 0.82 * math.sin(longitudinal * math.pi)

        curved_x = normalized_x * settings.width * width_profile
        curved_y = normalized_y * settings.length * 0.5
        ridge = math.exp(-(curved_x / max(settings.width * 0.22, 1e-6)) ** 2)
        arch = math.sin(longitudinal * math.pi)

        vert.co.x = curved_x + settings.width * 0.06 * arch
        vert.co.y = curved_y
        vert.co.z = settings.curve_height * (0.55 * ridge + 0.45 * arch)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def create_apple_body(
    collection: bpy.types.Collection, settings: BodySettings
) -> bpy.types.Object:
    remove_existing_object(BODY_OBJECT_NAME)
    mesh = build_apple_body_mesh(settings)
    shade_smooth(mesh)

    body = bpy.data.objects.new(BODY_OBJECT_NAME, mesh)
    collection.objects.link(body)

    material = create_apple_skin_material(settings)
    assign_material(body, material)

    subdivision = body.modifiers.new(name="Subdivision", type="SUBSURF")
    subdivision.levels = settings.subdivision_levels
    subdivision.render_levels = settings.subdivision_levels
    return body


def create_apple_stem(
    collection: bpy.types.Collection, body_settings: BodySettings, settings: StemSettings
) -> bpy.types.Object:
    remove_existing_object(STEM_OBJECT_NAME)
    mesh = build_stem_mesh(settings)
    shade_smooth(mesh)

    stem = bpy.data.objects.new(STEM_OBJECT_NAME, mesh)
    collection.objects.link(stem)

    stem.location = (0.0, 0.0, body_settings.radius * body_settings.height_scale * settings.top_height_ratio)
    stem.rotation_euler = rotation_to_radians(settings.rotation_degrees)

    material = create_simple_material(STEM_MATERIAL_NAME, settings.color, settings.roughness)
    assign_material(stem, material)
    return stem


def create_apple_leaf(
    collection: bpy.types.Collection,
    body_settings: BodySettings,
    stem_settings: StemSettings,
    settings: LeafSettings,
) -> bpy.types.Object:
    remove_existing_object(LEAF_OBJECT_NAME)
    mesh = build_leaf_mesh(settings)
    shade_smooth(mesh)

    leaf = bpy.data.objects.new(LEAF_OBJECT_NAME, mesh)
    collection.objects.link(leaf)

    stem_base_height = body_settings.radius * body_settings.height_scale * stem_settings.top_height_ratio
    leaf.location = (
        settings.offset[0] * body_settings.radius,
        settings.offset[1] * body_settings.radius,
        stem_base_height + settings.offset[2] * body_settings.radius,
    )
    leaf.rotation_euler = rotation_to_radians(settings.rotation_degrees)

    material = create_simple_material(LEAF_MATERIAL_NAME, settings.color, settings.roughness)
    assign_material(leaf, material)

    solidify = leaf.modifiers.new(name="Solidify", type="SOLIDIFY")
    solidify.thickness = settings.thickness
    solidify.offset = 0.0

    subdivision = leaf.modifiers.new(name="Subdivision", type="SUBSURF")
    subdivision.levels = settings.subdivision_levels
    subdivision.render_levels = settings.subdivision_levels
    return leaf


def activate_only(obj: bpy.types.Object) -> None:
    for scene_object in bpy.context.scene.objects:
        scene_object.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


def main() -> None:
    validate_config(APPLE_CONFIG)

    collection = ensure_collection(COLLECTION_NAME)
    body = create_apple_body(collection, APPLE_CONFIG.body)
    create_apple_stem(collection, APPLE_CONFIG.body, APPLE_CONFIG.stem)

    if APPLE_CONFIG.leaf.enabled:
        create_apple_leaf(collection, APPLE_CONFIG.body, APPLE_CONFIG.stem, APPLE_CONFIG.leaf)
    else:
        remove_existing_object(LEAF_OBJECT_NAME)

    configure_lighting()
    create_studio_floor(body, FLOOR_CONFIG)
    configure_camera(CAMERA_CONFIG)
    activate_only(body)
    print(f"Created apple model in collection '{COLLECTION_NAME}'")


if __name__ == "__main__":
    main()
