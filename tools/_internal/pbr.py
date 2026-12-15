"""Convert Rodin Shaded / unlit Emission Blender materials to relightable Principled PBR."""

import bpy


def _default_roughness(mat_name):
    low = mat_name.lower()
    if "enamel" in low or "teeth" in low:
        return 0.28
    if "tongue" in low or "vermilion" in low:
        return 0.40
    if "body" in low or "shaded" in low:
        return 0.68
    return 0.55


def _set_pbr_defaults(bsdf, mat_name):
    rough = bsdf.inputs.get("Roughness")
    if rough and not rough.is_linked and rough.default_value >= 0.9:
        rough.default_value = _default_roughness(mat_name)
    elif rough and not rough.is_linked and any(k in mat_name.lower() for k in ("enamel", "tongue", "vermilion")):
        rough.default_value = _default_roughness(mat_name)
    spec = bsdf.inputs.get("Specular IOR Level")
    if spec and not spec.is_linked:
        spec.default_value = 0.35
    metal = bsdf.inputs.get("Metallic")
    if metal and not metal.is_linked:
        metal.default_value = 0.0
    ec = bsdf.inputs.get("Emission Color")
    if ec:
        ec.default_value = (0.0, 0.0, 0.0, 1.0)
    es = bsdf.inputs.get("Emission Strength")
    if es:
        es.default_value = 0.0


def convert_material_to_pbr(material):
    """Replace unlit Emission paths with Principled BSDF Base Color and zero emission."""
    if not material or not material.node_tree:
        return False
    tree = material.node_tree
    nodes = tree.nodes
    links = tree.links
    changed = False

    # 1. Convert standalone ShaderNodeEmission nodes into ShaderNodeBsdfPrincipled.
    for node in list(nodes):
        if node.type != "EMISSION":
            continue
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = node.location
        bsdf.label = node.label or f"{node.name} (PBR)"

        col_in = node.inputs["Color"]
        if col_in.is_linked:
            for link in list(col_in.links):
                links.new(link.from_socket, bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = tuple(col_in.default_value)

        bsdf.inputs["Roughness"].default_value = _default_roughness(material.name)
        _set_pbr_defaults(bsdf, material.name)

        out = node.outputs["Emission"]
        for link in list(out.links):
            links.new(bsdf.outputs["BSDF"], link.to_socket)
        nodes.remove(node)
        changed = True

    # 2. On Principled BSDF nodes, move Emission Color texture to Base Color if Base Color is unlinked,
    #    then clear all emission links and zero Emission Strength.
    for node in nodes:
        if node.type != "BSDF_PRINCIPLED":
            continue
        bc = node.inputs.get("Base Color")
        ec = node.inputs.get("Emission Color")
        es = node.inputs.get("Emission Strength")
        if not bc or not ec:
            continue

        had_emission = ec.is_linked or (es and es.default_value > 0.0 and any(c > 0.0 for c in ec.default_value[:3]))
        if not bc.is_linked and ec.is_linked:
            for link in list(ec.links):
                links.new(link.from_socket, bc)
                links.remove(link)
            changed = True
        elif ec.is_linked:
            for link in list(ec.links):
                links.remove(link)
            changed = True

        if had_emission:
            _set_pbr_defaults(node, material.name)
            changed = True
        elif es and es.default_value != 0.0:
            es.default_value = 0.0
            changed = True

    return changed


def convert_scene_to_pbr():
    """Convert all materials in the current Blender file to relightable PBR."""
    converted = []
    for mat in bpy.data.materials:
        if convert_material_to_pbr(mat):
            converted.append(mat.name)
    return converted
