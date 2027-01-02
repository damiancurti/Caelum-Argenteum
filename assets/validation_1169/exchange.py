"""Exchange formats for the single-pose design review. No action bank or gameplay data."""

import bpy
import numpy as np
from struct import pack


def save(out, items, palette):
    graph = bpy.context.evaluated_depsgraph_get()
    entries = list(palette.values())
    # One luminance ramp per swatch. Bake a key and rim into the trial UVs.
    height = 32 * len(entries)
    atlas = bpy.data.images.new("Review palette", width=256, height=height, alpha=False)
    values = np.linspace(0.0, 3.65, 256)[:, None]
    pixels = np.ones((height, 256, 4), dtype=np.float32)
    for row, m in enumerate(entries):
        color = np.array(m.diffuse_color[:3])
        pixels[height - (row + 1) * 32 : height - row * 32, :, :3] = np.clip(
            values * color + 0.092 * np.maximum(values - 1.9, 0.0) ** 2 * m.metallic, 0.0, 1.0
        )
    pixels[:, :, :3] = pixels[:, :, :3] ** (1 / 2.2)
    atlas.pixels.foreach_set(pixels.ravel())
    atlas.filepath_raw = str(out / "swatches.png")
    atlas.file_format = "PNG"
    atlas.save()
    xyz, normals, uv, tris = [], [], [], []
    total = 0
    for obj in items:
        ev = obj.evaluated_get(graph)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        count = len(mesh.vertices)
        p = np.empty((count, 3), np.float32)
        n = np.empty_like(p)
        mesh.vertices.foreach_get("co", p.ravel())
        mesh.vertices.foreach_get("normal", n.ravel())
        tx = np.array(ev.matrix_world)
        p = p @ tx[:3, :3].T + tx[:3, 3]
        n = n @ np.linalg.inv(tx[:3, :3])
        n /= np.maximum(1.0e-5, np.linalg.norm(n, axis=1, keepdims=True))
        k = entries.index(obj.data.materials[0])
        mat = entries[k]
        m = mat.metallic
        key = np.maximum(n @ [0.59, -0.45, 0.67], 0.0)
        rim = np.maximum(n @ [-0.8, 0.25, 0.54], 0.0)
        shine = np.maximum(n @ [0.82, -0.29, 0.49], 0.0) ** 14
        intensity = 0.53 + key * 0.98 + rim * 0.97 + shine * (m * 1.97 + 0.16)
        if "Complexion" in mesh.color_attributes:
            attr = np.empty((count, 4), np.float32)
            mesh.color_attributes["Complexion"].data.foreach_get("color", attr.ravel())
            intensity *= attr[:, 1]
        coords = np.stack(
            [np.clip(intensity / 3.65, 0.01, 0.99), np.full(count, (k + 0.5) / len(entries))], axis=1
        )
        f = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", f.ravel())
        tris.append(f + total)
        total += count
        xyz.append(p)
        uv.append(coords)
        normals.append(n)
        ev.to_mesh_clear()
    p, n, st, faces = map(np.concatenate, (xyz, normals, uv, tris))
    assert np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(st).all()
    assert np.abs(p).max() < 511 and faces.min() >= 0 and faces.max() < len(p)
    vertices = np.empty((len(p), 4), dtype="<i2")
    vertices[:, :3] = np.rint(p * 64)
    lat = np.rint(np.arctan2(n[:, 1], n[:, 0]) * 128 / np.pi).astype(int) & 255
    lng = np.rint(np.arccos(np.clip(n[:, 2], -1.0, 1.0)) * 128 / np.pi).astype(int) & 255
    vertices[:, 3] = ((lat << 8) | lng).astype("<i2")
    skin = pack("<64sI", b"swatches.png", 0)
    surfaces = []
    for i in range(0, len(faces), 44000):
        indices, local = np.unique(faces[i : i + 44000].ravel(), return_inverse=True)
        assert len(indices) < 65535
        tri = local.astype("<u4").tobytes()
        coords = st[indices].astype("<f4").tobytes()
        pose = vertices[indices].tobytes()
        a = 108 + len(tri)
        b = a + len(skin)
        c = b + len(coords)
        hdr = pack(
            "<4s64s10I",
            b"IDP3",
            f"Study-{len(surfaces)}".encode(),
            0,
            1,
            1,
            len(indices),
            len(local) // 3,
            108,
            a,
            b,
            c,
            c + len(pose),
        )
        surfaces.append(hdr + tri + skin + coords + pose)
    info = pack("<10f16s", *p.min(0), *p.max(0), 0, 0, 0, np.linalg.norm(p, axis=1).max(), b"guard")
    header = pack(
        "<4sI64s9I",
        b"IDP3",
        15,
        b"Domingo review",
        0,
        1,
        0,
        len(surfaces),
        1,
        108,
        164,
        164,
        164 + sum(map(len, surfaces)),
    )
    (out / "guard.md3").write_bytes(header + info + b"".join(surfaces))
    print(
        "REVIEW", len(items), "meshes", len(p), "vertices", len(faces), "triangles", len(surfaces), "surfaces"
    )


def editable(out, items, rig, cam, tag="Domingo"):
    bpy.ops.object.select_all(action="DESELECT")
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file:
            im.pack()
    rig.hide_set(True)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 6.0
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
    bpy.context.scene.camera = cam
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (tag + ".blend")), compress=True, relative_remap=False)
    # GLB is a static interchange copy with flat base colors. Keep procedural nodes in the .blend.
    bpy.context.scene.unit_settings.scale_length = 1.0
    for item in items:
        # Apply each evaluated deformation before changing the cm basis to meters.
        bpy.context.view_layer.objects.active = item
        item.select_set(True)
        for mod in list(item.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        item.scale *= 0.01
        item.location *= 0.01
        for m in item.data.materials:
            p = m.node_tree.nodes.get("Principled BSDF")
            for socket in p.inputs:
                for link in list(socket.links):
                    m.node_tree.links.remove(link)
    bpy.ops.export_scene.gltf(
        filepath=str(out / (tag + ".glb")),
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_skins=False,
        export_apply=True,
        export_yup=True,
        export_attributes=False,
        export_vertex_color="NONE",
        export_texcoords=False,
    )
