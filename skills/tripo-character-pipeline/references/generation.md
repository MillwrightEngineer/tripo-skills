# Generation reference

Checked 2026-12-24 against `tripo-cli` 0.11.6. Models and prices change: confirm with `tripo models` and `tripo docs --topic commands/generate` before quoting them. One credit is listed at $0.01.

## Choosing a 3D model

| Need | Model | Listed credits |
|---|---|---|
| Animated or game character, editable topology | `tripo-p2` (default), max 50,000 triangles or 25,000 quads | 100 to 130 |
| Dense shape and colour reference | `tripo-v3.1`, `geometry_quality=detailed` | 10 to 50, plus 20 for detailed |
| Densest sculpt, or low-resolution art (`upscale=true`) | `tripo-v3.5` (preview) | 30 to 60, plus 15 for detailed |
| Model split into editable parts | `tripo-v3.1`, `generate_parts=true` (arrives untextured) | plus 20 |

- `quad=true` always returns FBX, because GLB cannot store quads. It keeps the real quads, so use it whenever the mesh will be cleaned or reshaped in Blender, even if Tripo rigs it afterwards. Leave it off and take GLB only when nobody will edit the mesh.
- A talking or closely viewed character often needs both a dense reference and a working mesh. They are two paid generations, and they will not match exactly.
- `pbr` is off unless the user asks for it.
- A seed (`--seed N`) repeats a geometry attempt. `task.json` in the output folder records it.

## Tested commands

`--dry-run --json` plans offline with no credits. Remove it only after the cost gate. It exists on `make` and `model texture` only.

```bash
# Working mesh from four views (names containing front/back/left/right are recognised)
tripo make front.png back.png left.png right.png --model tripo-p2 \
  -p quad=true -p face_limit=20000 --name body --dry-run --json

# Dense reference from the same views
tripo make front.png back.png left.png right.png --model tripo-v3.1 \
  -p geometry_quality=detailed --name body_hd --dry-run --json

# Re-texture a finished mesh from the reference art
tripo model texture character.glb --texture-quality detailed \
  -p 'texture_prompt={"image":"./front.png"}' --dry-run --json
```

`generation_credits_estimate: null` means "not estimated", never free.

Other list prices: texture 10 (standard), 20 (detailed), 30 (extreme); `mesh decimate` 10 to 40 (v2.0 and v3.0 give 500 to 20,000 triangles or up to 10,000 quads; v1.0 goes higher but does not bake textures); `mesh uv` 20 with at most 80,000 triangles in. Rig, rig-check, animation and image prices are not shown by the CLI: say so, and point to the pricing page.

## Art steps

```bash
tripo generate image-to-image art.png --prompt "same character, full body, front view, T-pose, empty hands, bald, clean-shaven, plain close-fitting clothes, plain background" --name pose
tripo generate image-to-multiview @pose --name views
```

These cost credits and have no dry run. Approve the picture before the multiview, and the multiview before 3D.

To build from the views, pass the downloaded image files to `make` as above, naming them front/back/left/right: that route has a dry run. `tripo generate multiview-to-model @views` takes the task directly but has none.

## Separate parts

One isolated image per part, on a plain background, with nothing wearing or holding it. For example: "only the beard from this character, front view, no face, plain background". Each part is its own paid image and paid 3D generation, so list them all in the total. Simple parts, such as an apron or a hammer, are often quicker to model in Blender for no credits: offer that.

Set `face_limit` per part, well below the body's.

Order of work:

1. Generate, inspect and clean the body until its shape is final.
2. Rig the body alone, then retarget its animations.
3. In Blender, add the parts to the animated body. Rigid ones (hammer, helmet) attach to one bone; a beard goes on the head or jaw bone; cloth that bends takes skin weights from the body.
4. Export, then inspect the result.

Attaching parts comes last because `retarget` accepts only a Tripo rig task, never an edited file.

## Rig and animate

```bash
tripo anim check @body                      # riggable? which body type?
tripo task get <check_task_id> --json       # read rig_type
tripo anim rig @body --rig-type biped --spec mixamo --out-format glb --name body_rig
tripo anim retarget @body_rig --animation preset:idle preset:walk preset:slash --animate-in-place --out-format glb
```

**Cleaned the mesh in Blender? Pass the exported file, not `@body`,** which is still the uncleaned generation:

```bash
tripo anim check body_clean.glb
tripo anim rig body_clean.glb --rig-type biped --spec mixamo --out-format glb --name body_rig
```

- Always name the model being rigged (task or file). After a check, `@last` is the check task, not the model.
- Body types: biped, quadruped, hexapod, octopod, avian, serpentine, aquatic. Avian and "others" have no preset animations.
- `--spec` (biped only): `mixamo`, `unity`, `unreal`, `actorcore`, `vrm`, or `tripo`.
- Preset names depend on body type and rig model: `tripo docs --topic commands/process`. Biped basics: idle, walk, run, jump, climb, slash, shoot, hurt, fall, turn.
- **Sending a file instead of a task id rescales it.** The result reports `normalize_scale`; divide by it to get the original size back. Uploads stop at 150 MB per model.
- Up to five animations per retarget, billed per animation. `--animate-in-place` when game code moves the character.
- **Auto-rig the final mesh, not a draft.** Any later shape or topology change means rigging again.
- Automatic rigs cover the body. Talking faces need shape keys built in Blender.
- After downloading, run `inspect_glb.py`: joints, skin weights and clips must be there.

## Format

| Destination | Format |
|---|---|
| Blender, still editing | FBX if quads matter, otherwise GLB |
| Godot, web | GLB |
| Unity, Unreal | FBX, with the matching `--spec` |
| Apple AR | USDZ |
| 3D printing | STL, or 3MF |

## When it fails

- Exit 4 (credits): stop and pass on the top-up link. Do not try other settings.
- Exit 5 (content policy): tell the user. Do not reword and resubmit repeatedly.
- Exit 7 or a timeout: the task may exist and be billed. Check `tripo history`, `tripo task get <id> --download` and `tripo balance` before submitting again.
- Download links expire in minutes, so fetch by task id rather than saving links.
