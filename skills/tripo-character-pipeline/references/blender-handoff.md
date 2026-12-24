# Blender handoff

## Getting the model in

- **GLB:** File > Import > glTF 2.0. Opening a `.glb` as if it were a `.blend` fails.
- **DCC Bridge:** sends models from Tripo Studio in the browser to a running Blender. It is separate from the CLI and MCP. It listens on `127.0.0.1:60600`, so run one Blender at a time.
- GLB splits points along UV seams. For shape work, weld them or any smoothing tears the mesh into islands:

```python
bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True)
```

- Keep an unwelded original for its UVs and custom normals. Imported normals can differ from the real surface, so judge shape with plain grey material.
- Run scripted checks with `blender -b --factory-startup`. Otherwise background Blender also starts add-ons, including the DCC Bridge on its port.
- Move heavy data with `foreach_get` and numpy. Python loops over millions of points take tens of minutes.

## First checks

Count and report before planning: loose pieces, open edges, edges with more than two faces, UV coverage, textures. One mesh object can hold dozens of loose pieces, such as eyes, teeth and hair.

Then cut horizontal sections through the body. Look for thighs joined below the crotch and upper arms joined to the chest. Raise this at the start: it usually decides whether the body is usable.

## Recovering quads from a Smart Mesh

Work on a copy, before new UVs:

```python
bpy.ops.mesh.tris_convert_to_quads(
    face_threshold=math.radians(40), shape_threshold=math.radians(40), uvs=True)
```

On three character files this turned 71 to 80 percent of the faces back into quads (with `uvs=False`). The share proves little by itself, because any triangle mesh gains quads this way. Render a wireframe and look for rings around the eyes, mouth and joints:

- Rings present: keep this topology and repair locally.
- No rings: retopologise that region.

`uvs=True` protects existing seams. Use `uvs=False` only if you will unwrap again.

## Known defects

| Defect | Handling |
|---|---|
| Lashes fused to lids | Replace the lid surface, then build lashes as separate pieces. Deleting the blades leaves torn roots. |
| Eyeballs fused or blank | Remove only faces lying wholly on the ball, keep the lid rim, add separate round eyeballs. The texture may still hold a good iris to bake. |
| Hair or beard fused to skin | Separate by colour and by distance from the skin together; colour alone fails in shadow. Regenerating it separately is often cheaper. |
| Hair shadow painted into skin | Repaint to a flat skin tone first, add detail later. |
| Nostrils and ear canals are painted dents | Model them as real openings. |
| Straps and ties | Often thin free tubes. Cut them out and cap the holes before any smoothing, which would shrink them to threads. |
| Thighs or armpits webbed | Do not smooth through. Cut and rebuild, or move to a base mesh. |
| Left and right differ | Fit each side to itself. Mirror only if asked. |

## Taking shape or colour from another source

- Align locally around each feature. One whole-head alignment leaves features offset.
- Replace a feature as a unit. Swapping part of a nose looks worse than either whole nose.
- Whole-surface nearest-point fitting crumples lips, lids, nostrils and ears. Sample the source as a height map or along rays from inside the head.
- For a size change, move the whole region and everything attached to it with one blended transform.
- Bake only where the two surfaces nearly coincide. Elsewhere paint or project from the art.

## Building on a parametric base

Choose this when limbs are fused, proportions are wrong, or clean body loops matter more than the exact sculpt.

1. Measure the generated body: heights, widths and girths as a share of overall height.
2. Define joints by the same rule on both bodies, or the gaps you measure are false.
3. Fit with the base mesh's own sliders first, then a lattice. Avoid hand-moving points or shrinkwrap.
4. Compare the measurements after every round, and confirm limbs stay separate.

## Before rigging

- Shape approved in plain grey from the front, three-quarter, sides and back.
- Limbs separate, hidden sides clean, no loose points or stray pieces.
- Eyes, teeth, hair, beard, clothes and props are separate objects.
- Real-world scale, transforms applied, facing direction agreed.
- Section outlines and volume compared with the approved version: smoothing quietly shrinks limbs.
- Final topology. For a talking face: closed neutral mouth, mouth interior, lids that can close.
