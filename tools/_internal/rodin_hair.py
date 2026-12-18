"""Extract UV-preserving surfaces from single-mesh Rodin GLBs (PBR or Shaded)."""
import bpy
import numpy as np


def selection_image(path):
    # Shaded and PBR exports share UVs. The authored cutoffs refer to the
    # Shaded pixels, never to the relightable albedo or its normal/ORM maps.
    image = bpy.data.images.load(str(path.parent / "selection-shaded.png"), check_existing=False)
    image.colorspace_settings.name = "sRGB"
    return image


def _crown_component(triangles, count, crown):
    # Collapse parent chains before checking convergence: a chain can still
    # shorten even when no pair of roots needs to be merged.
    labels = np.arange(count)
    while True:
        a, b, c = labels[triangles].T
        lowest = np.minimum(np.minimum(a, b), c)
        updated = labels.copy()
        for column in (a, b, c):
            np.minimum.at(updated, column, lowest)
        updated = updated[updated[updated]]
        if np.array_equal(updated, labels):
            return labels[triangles[:, 0]] == labels[crown]
        labels = updated


def _hair_mask(points, triangles, uv, image):
    # The GLB contains a single textured bust, not a separate hair material.
    # Sample the Shaded map in the original UVs before fitting the geometry.
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    u, v = uv.mean(axis=1).T
    red, _, blue, _ = pixels.reshape(height, width, 4)[
        (v * height).astype(int), (u * width).astype(int)
    ].T
    dark_hair = (red - blue < .155 * red + .038) & (red < .68)

    # Exclude eyebrows and collar. Retain highlights away from the hairline.
    x, y, z = points[triangles].mean(axis=1).T
    fringe_floor = np.where(abs(x) < .32, 1.19, 1.12)
    floor = np.where(y < -.30, fringe_floor, np.where(y < .12, .77, .508))
    keep = (z > 1.41) | ((y > -.22) & (z > 1.14)) | ((z > floor) & dark_hair)

    # Neighbour votes close isolated texture holes without moving strand tips.
    degree = np.bincount(triangles.ravel(), minlength=len(points))
    for _ in range(2):
        votes = np.bincount(triangles[keep].ravel(), minlength=len(points))
        keep = (2 * votes > degree)[triangles].sum(axis=1) >= 2
    keep &= ~np.any(triangles == np.roll(triangles, 1, axis=1), axis=1)
    keep[keep] = _crown_component(triangles[keep], len(points), points[:, 2].argmax())
    return keep


def _ramp(start, end, x):
    t = np.clip((x - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


def extract_surface(path, name, select, transform, *, packed_color=False):
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    obj, = bpy.context.selected_objects
    source = obj.data
    material = obj.active_material
    maps = [n.image for n in material.node_tree.nodes if n.type == "TEX_IMAGE"]
    if (len(source.polygons) != 500000 or len(source.loops) != 1500000
            or len(maps) != 3 or not all(m and m.packed_file for m in maps)):
        raise ValueError("Expected a 500k-triangle Rodin GLB with packed PBR maps")

    # Rejoin coincident positions for connectivity, but keep every face corner's UV.
    coords = np.empty((len(source.vertices), 3), np.float32)
    corners = np.empty((len(source.polygons), 3), np.int32)
    uv = np.empty((*corners.shape, 2), np.float32)
    source.vertices.foreach_get("co", coords.ravel())
    source.loops.foreach_get("vertex_index", corners.ravel())
    source.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    points, inverse = np.unique(coords, axis=0, return_inverse=True)
    triangles = inverse.ravel()[corners]
    if packed_color:
        # The base color is the only sRGB image in the packed glTF material.
        image, = [m for m in maps if m.colorspace_settings.name == "sRGB"]
        keep = select(points, triangles, uv, image)
    else:
        image = selection_image(path)
        try:
            keep = select(points, triangles, uv, image)
        finally:
            bpy.data.images.remove(image)
    used, indices = np.unique(triangles[keep], return_inverse=True)

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(used))
    mesh.vertices.foreach_set("co", transform(points[used]).astype(np.float32).ravel())
    mesh.loops.add(indices.size)
    mesh.loops.foreach_set("vertex_index", indices.astype(np.int32).ravel())
    mesh.polygons.add(indices.size // 3)
    mesh.polygons.foreach_set("loop_start", np.arange(0, indices.size, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    layer = mesh.uv_layers.new(name="UVMap", do_init=False)
    layer.uv.foreach_set("vector", uv[keep].ravel())
    mesh.update(calc_edges=True)
    mesh.materials.append(material)
    obj.data = mesh
    obj.name = name
    obj["Source"] = path.name
    return obj
