#!/usr/bin/env python3
"""Report what a .glb file really contains, without opening Blender.

Read-only, standard library only. Reads just the JSON header, so a 200 MB
file takes well under a second.

    python3 inspect_glb.py model.glb [more.glb ...] [--json]

Exit code: 0 = every file was read, 1 = at least one could not be read.
"""
import argparse
import json
import os
import struct
import sys

GLB_MAGIC = b"glTF"
JSON_CHUNK = 0x4E4F534A
UV_TASK_LIMIT = 80_000       # Tripo's UV step fails above this many triangles
DENSE = 500_000              # sculpt density: a reference, not a working mesh
MODES_WITH_TRIANGLES = {4: "list", 5: "strip", 6: "fan"}


class GlbError(Exception):
    pass


def read_header(path):
    size = os.path.getsize(path)
    with open(path, "rb") as handle:
        head = handle.read(20)
        if len(head) < 20 or head[:4] != GLB_MAGIC:
            raise GlbError("not a binary glTF (.glb) file")
        version, total, length, kind = struct.unpack("<IIII", head[4:20])
        if version != 2:
            raise GlbError(f"glTF version {version} is not supported")
        if kind != JSON_CHUNK:
            raise GlbError("first chunk is not JSON; the file is damaged")
        if total > size:
            raise GlbError(f"truncated: header says {total} bytes, file has {size}")
        if 20 + length > size:
            raise GlbError("truncated: JSON header is incomplete")
        try:
            return json.loads(handle.read(length)), size
        except ValueError as error:
            raise GlbError(f"JSON header is damaged ({error})") from error


def triangle_count(primitive, accessors):
    mode = primitive.get("mode", 4)
    if mode not in MODES_WITH_TRIANGLES:
        return 0
    source = primitive.get("indices", primitive["attributes"].get("POSITION"))
    count = accessors[source]["count"]
    return count // 3 if mode == 4 else max(count - 2, 0)


def inspect(path):
    try:
        data, size = read_header(path)
        accessors = data.get("accessors", [])
        meshes = data.get("meshes", [])
        primitives = [p for m in meshes for p in m["primitives"]]
        report = {
            "file": path,
            "megabytes": round(size / 1e6, 1),
            "meshes": len(meshes),
            "triangles": sum(triangle_count(p, accessors) for p in primitives),
            "vertices": sum(accessors[p["attributes"]["POSITION"]]["count"]
                            for p in primitives if "POSITION" in p["attributes"]),
            "meshes_with_uvs": sum(
                any("TEXCOORD_0" in p["attributes"] for p in m["primitives"]) for m in meshes),
            "images": len(data.get("images", [])),
            "materials": len(data.get("materials", [])),
            "skeleton_joints": [len(s["joints"]) for s in data.get("skins", [])],
            "skinned": any("JOINTS_0" in p["attributes"] for p in primitives),
            "animations": [a.get("name", "(unnamed)") for a in data.get("animations", [])],
            "shape_keys": max((len(p.get("targets", [])) for p in primitives), default=0),
            "extensions": sorted(data.get("extensionsRequired", [])),
            "generator": data.get("asset", {}).get("generator", "unknown"),
        }
    except GlbError:
        raise
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise GlbError(f"glTF structure is damaged ({type(error).__name__}: {error})") from error
    report["notes"] = notes(report)
    return report


def notes(r):
    out = []
    if not r["meshes"]:
        out.append("No mesh in this file.")
        return out
    if not r["skeleton_joints"]:
        out.append("NO SKELETON: not rigged, whatever the file name says.")
    elif not r["skinned"]:
        out.append("Skeleton present but no skin weights: the mesh will not follow it.")
    if r["skeleton_joints"] and not r["animations"]:
        out.append("Skeleton but no animation clips.")
    if r["meshes_with_uvs"] < r["meshes"]:
        out.append(f"{r['meshes'] - r['meshes_with_uvs']} of {r['meshes']} meshes have no UVs: "
                   "image textures cannot show there.")
    if not r["images"]:
        out.append("No textures: geometry only.")
    if r["triangles"] > DENSE:
        out.append("Sculpt density: use as shape/colour reference or bake source, not as the working mesh.")
    elif r["triangles"] > UV_TASK_LIMIT:
        out.append(f"Over {UV_TASK_LIMIT:,} triangles: decimate before Tripo's UV step.")
    if r["meshes"] == 1:
        out.append("One mesh object: check in Blender for loose pieces and for parts fused together.")
    return out


def main():
    parser = argparse.ArgumentParser(description="Report what .glb files really contain.")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--json", action="store_true", help="print one JSON list")
    args = parser.parse_args()
    reports, failed = [], False
    for path in args.files:
        try:
            reports.append(inspect(path))
        except (GlbError, OSError) as error:
            failed = True
            reports.append({"file": path, "error": str(error)})
    if args.json:
        print(json.dumps(reports, indent=2))
        return failed
    for r in reports:
        print(f"\n{r['file']}")
        if "error" in r:
            print(f"  ERROR: {r['error']}")
            continue
        for key, value in r.items():
            if key in ("file", "notes"):
                continue
            if isinstance(value, bool):
                value = "yes" if value else "no"
            elif isinstance(value, list):
                value = ", ".join(map(str, value)) or "none"
            elif isinstance(value, int):
                value = f"{value:,}"
            print(f"  {key.replace('_', ' '):16} {value}")
        for note in r["notes"]:
            print(f"  ! {note}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
