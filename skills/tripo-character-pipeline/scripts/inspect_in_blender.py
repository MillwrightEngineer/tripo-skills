"""Read-only report on FBX, GLB, OBJ or STL files, using Blender's importers.

Run:  blender -b --factory-startup --python-exit-code 1 \
          --python inspect_in_blender.py -- model.fbx [more files ...]

Use it for FBX (inspect_glb.py reads GLB only) and to count quads and loose
pieces. Nothing is saved. --factory-startup keeps add-ons such as the Tripo
DCC Bridge from starting.
"""
import os
import sys

import bpy

IMPORTERS = {
    ".fbx": lambda p: bpy.ops.wm.fbx_import(filepath=p),
    ".glb": lambda p: bpy.ops.import_scene.gltf(filepath=p, merge_vertices=True),
    ".gltf": lambda p: bpy.ops.import_scene.gltf(filepath=p, merge_vertices=True),
    ".obj": lambda p: bpy.ops.wm.obj_import(filepath=p),
    ".stl": lambda p: bpy.ops.wm.stl_import(filepath=p),
}


def loose_pieces(mesh):
    """Count connected groups, treating points at the same position as joined.

    Files split points at UV seams and hard edges, which would inflate the count.
    """
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first_at = {}
    for v in mesh.vertices:
        spot = tuple(round(c, 6) for c in v.co)
        parent[v.index] = first_at.setdefault(spot, v.index)
    for edge in mesh.edges:
        a, b = edge.vertices
        parent[root(a)] = root(b)
    return sum(1 for i, p in enumerate(parent) if i == p)


def report(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in IMPORTERS:
        raise ValueError(f"unsupported file type {ext or '(none)'}")
    if not os.path.isfile(path):
        raise ValueError("file not found")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in IMPORTERS[ext](path):
        raise ValueError("import failed")

    # The glTF importer adds a helper shape for drawing bones; it is not model data.
    helpers = {pb.custom_shape for o in bpy.data.objects if o.pose
               for pb in o.pose.bones if pb.custom_shape}
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in helpers]
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not meshes and not rigs:
        raise ValueError("no meshes or skeleton found")

    print(f"\n{path}")
    for obj in meshes:
        me = obj.data
        sides = [p.loop_total for p in me.polygons]
        quads = sum(1 for s in sides if s == 4)
        share = 100 * quads / len(sides) if sides else 0
        pieces = loose_pieces(me) if len(me.vertices) <= 500_000 else "skipped (dense mesh)"
        weighted = sum(1 for v in me.vertices if v.groups)
        print(f"  mesh {obj.name}: {len(sides):,} faces ({share:.0f}% quads), "
              f"{sum(s - 2 for s in sides):,} triangles, loose pieces: {pieces}, "
              f"UV maps: {len(me.uv_layers)}, weighted points: {weighted:,}/{len(me.vertices):,}, "
              f"size: {' x '.join(f'{d:.3f}' for d in obj.dimensions)}")
    print(f"  bones: {sum(len(r.data.bones) for r in rigs)}"
          f"{'' if rigs else '  -> NOT RIGGED'}")
    print(f"  clips: {', '.join(a.name for a in bpy.data.actions) or 'none'}")
    print(f"  images: {sum(1 for i in bpy.data.images if i.type == 'IMAGE')}")


files = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not files:
    sys.exit("usage: blender -b --factory-startup --python inspect_in_blender.py -- FILE [FILE ...]")
failed = False
for name in files:
    try:
        report(os.path.abspath(name))
    except Exception as err:  # keep going, so one bad file does not hide the others
        failed = True
        print(f"\n{name}\n  ERROR: {err}")
sys.stdout.flush()
if failed:
    sys.exit(1)
