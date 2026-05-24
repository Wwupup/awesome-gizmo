# Awesome Gizmo

Blender-authored transform gizmo prototype for a future OpenSceneGraph runtime.

The working idea is deliberately split in two:

- Blender owns the visual asset.
- Runtime code owns picking, drag constraints, and transform updates.

The current web app uses Three.js only as a fast preview sandbox.

## Visual Direction

The current asset is V2, aiming for a lightweight aerospace-instrument feel:

- Shorter satin-metal translation arrows.
- Smaller semi-transparent rotation arcs with intentional gaps.
- Plane handles reduced to subtle glass corner brackets.
- No far-end `X/Y/Z` text labels.
- Smaller pearl-like pivot core.
- Runtime hover/active states provide most of the emphasis.

V3 is a Blender-like no-scale version:

- Minimal axis lines and compact end handles.
- Thin partial rotation arcs.
- No scale handles, scale planes, or far-end labels.
- Hidden pick proxies remain thicker than the visible handles for usability.

V3 R2 fixes the first draft:

- X/Y/Z translation tips are all arrows.
- The neutral gray/white outer view ring is removed.
- Rotation arcs leave gaps near the positive translation axes and occupy the opposite side.

V3 R3 further shortens the rotation handles:

- Each rotation handle is about one third of a circle.
- Each arc is positioned on the side opposite its matching positive translation axis.

V3 R4 keeps R3 and flips only the red X rotation arc to the expected side.

V3 R5 keeps R4 and rotates only the blue Z rotation arc 90 degrees counterclockwise around the Z translation axis.

## Current Files

- `tools/create_gizmo_asset.py`: Generates the gizmo mesh in Blender and exports `public/assets/gizmo.glb`.
- `tools/create_blender_like_gizmo_asset.py`: Generates the V3 Blender-like no-scale gizmo.
- `tools/simplify_glb_for_placeholder.py`: Simplifies high-poly GLB assets into placeholder variants.
- `public/assets/*.glb`: Versioned GLB assets with visual handles and hidden pick proxy meshes.
- `public/assets/manifest.json`: Asset catalog for comparing iterations.
- `src/main.js`: Three.js interaction preview.
- `scripts/check_blender_mcp_env.py`: Checks Blender MCP environment health.
- `docs/blender_mcp_gizmo_plan.md`: Design and environment notes.
- `docs/osg_gizmo_integration.md`: Final OSG integration guide.

## Run The Preview

```powershell
npm install
npm run dev
```

Open the Vite URL printed in the terminal.

To view a specific version:

```text
http://127.0.0.1:5173/?asset=gizmo-v3-blender-like-r5.glb
```

To preview spectator placeholder LODs:

```text
http://127.0.0.1:5173/spectator.html
http://127.0.0.1:5173/spectator.html?lod=proxy
http://127.0.0.1:5173/spectator.html?lod=low
```

Controls:

- Orbit with mouse drag outside gizmo handles.
- Hover gizmo handles to highlight.
- Drag X/Y/Z arrows to translate the demo cube.
- Drag X/Y/Z rings to rotate the demo cube.

## Regenerate The Blender Asset

If `blender` is on PATH:

```powershell
npm run asset:gizmo
```

If Blender is not on PATH:

```powershell
& 'D:\Softwares\Blender5.1\blender.exe' --background --python tools\create_gizmo_asset.py
```

To regenerate the Blender-like no-scale version:

```powershell
npm run asset:gizmo:v3
```

## Verify Blender MCP

```powershell
python scripts/check_blender_mcp_env.py --deep
```

## Spectator Placeholder Model

The original `Meshy_AI_Steampunk_Explorer_0523120712_texture.glb` is about
`45.7 MB` and roughly `488k` triangles, which is too heavy for a spectator
position marker.

Generated simplified variants:

- `Meshy_AI_Steampunk_Explorer_0523120712_texture_proxy.glb`: about `26.9k` triangles, `1.16 MB`, recommended for spectator placeholders.
- `Meshy_AI_Steampunk_Explorer_0523120712_texture_low.glb`: about `78.2k` triangles, `3.26 MB`, useful if the camera gets closer.
- `Meshy_AI_Steampunk_Explorer_0523120712_texture_medium.glb`: about `171k` triangles, `6.15 MB`, higher quality fallback.

Regenerate all variants:

```powershell
& 'D:\Softwares\Blender5.1\blender.exe' --background --python tools\simplify_glb_for_placeholder.py
```

Analyze only:

```powershell
& 'D:\Softwares\Blender5.1\blender.exe' --background --python tools\simplify_glb_for_placeholder.py -- --analyze-only
```

## OSG Migration Contract

When moving this into OSG, keep these concepts:

- Stable handle names: `translate_x`, `translate_y`, `translate_z`, `rotate_x`, `rotate_y`, `rotate_z`.
- Separate visual meshes from pick proxy meshes.
- Cache the object transform at mouse-down.
- Compute constrained deltas from mouse rays in world space.
- Apply drag updates against the cached transform, not against the continuously changing transform.
- Keep constant screen-size scaling for the gizmo root.

Do not copy the Three.js runtime structure directly into OSG. Treat it as a visual and interaction sketch.
