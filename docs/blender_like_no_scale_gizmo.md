# Blender-like No-scale Gizmo Feasibility

## Verdict

Yes, this is feasible and is likely a better target style than the current V2 asset.

Blender's transform gizmo looks professional because it is not trying to be a detailed 3D model. It is closer to a precise viewport overlay:

- thin colored rotation arcs
- tiny axis arrowheads
- small square/round translation handles
- low visual weight by default
- strong interaction affordance only on hover/active
- clear depth ordering and screen-space sizing

For our final OSG use case, we can implement the same design language without supporting scale.

## What To Keep From Blender

- Translate axes: red/green/blue axes with compact arrow or square end handles.
- Rotate rings: thin circular or partial circular arcs around the selected object.
- Center pivot: small white/gray disk or sphere.
- Screen-size stability: the gizmo should stay roughly the same apparent size while zooming.
- Low default opacity: only the active/hovered component should become prominent.
- Simple silhouettes: readable at small size, no decorative detail competing with the object.

## What To Remove

- Scale handles.
- Scale planes.
- Outer scale cage behavior.
- Blender-specific orientation mode details that are not needed in the first OSG version.

The screenshot's outer white circle looks like part of Blender's active transform affordance and viewport overlay. We can keep a simplified version as a neutral "rotation envelope", but it should be non-pickable or only used as a visual frame.

## Recommended V3 Asset Structure

Visual objects:

- `gizmo_visual_translate_x_axis`
- `gizmo_visual_translate_y_axis`
- `gizmo_visual_translate_z_axis`
- `gizmo_visual_translate_x_tip`
- `gizmo_visual_translate_y_tip`
- `gizmo_visual_translate_z_tip`
- `gizmo_visual_rotate_x_arc`
- `gizmo_visual_rotate_y_arc`
- `gizmo_visual_rotate_z_arc`
- `gizmo_visual_rotate_view_arc`
- `gizmo_visual_center_pivot`

Pick proxies:

- `gizmo_pick_translate_x`
- `gizmo_pick_translate_y`
- `gizmo_pick_translate_z`
- `gizmo_pick_rotate_x`
- `gizmo_pick_rotate_y`
- `gizmo_pick_rotate_z`
- `gizmo_pick_center_free_move`

Optional later:

- `gizmo_pick_translate_xy`
- `gizmo_pick_translate_yz`
- `gizmo_pick_translate_zx`

For the first Blender-like version, plane translation can be omitted or made visible only on modifier key/hover. The screenshot style works largely because it does not show large plane patches.

## Visual Design Rules

- Axis lines should be thin cylinders or screen-space lines, not thick rods.
- Arrowheads should be tiny triangular cones or 2D arrow triangles.
- Rotation arcs should be partial rings, about `220-280` degrees, not heavy full torus geometry.
- Default opacity should be around `0.55-0.75` for axes and `0.65` for arcs.
- Inactive elements during drag should fade to `0.15-0.25`.
- Active element should use higher brightness/emission and slightly thicker line.
- Avoid far-end text labels. Color is enough.
- Keep the center pivot smaller than the selected object's visual footprint.

## Runtime Implementation Notes

In OSG, Blender-like appearance is best implemented with a hybrid approach:

- Use Blender-generated mesh for preview and asset iteration.
- Use runtime-generated line/arc geometry for final OSG if screen-space thickness is important.
- Keep invisible world-space pick proxies for robust mouse interaction.

In the Three.js prototype, Blender assets are exported as glTF with Y-up
conversion. The visible handle names still use Blender/OSG semantic axes, so
the runtime maps translation handles explicitly:

- gizmo `X` -> Three `+X`
- gizmo `Y` translation -> Three `+Z`
- gizmo `Z` translation -> Three `-Y`

Rotation handles keep the prototype's tested handedness:

- gizmo `Y` rotation -> Three `-Z`
- gizmo `Z` rotation -> Three `+Y`

This mapping is a web-preview concern. In the final OSG integration, use the
OSG scene's coordinate convention directly and avoid copying this conversion
unless the imported asset has the same glTF Y-up transform.

For rotation:

1. Mouse down picks `rotate_x/y/z`.
2. Build the rotation plane from the selected object origin and axis.
3. Intersect the mouse ray with that plane.
4. Convert the hit vector to an angle around the axis.
5. During drag, apply angle delta to the cached initial rotation.

For translation:

1. Mouse down picks `translate_x/y/z`.
2. Compute closest point between the mouse ray and the selected axis.
3. Use delta along that axis to update the cached initial position.

## Web Prototype Plan

Next version should be `gizmo-v3-blender-like.glb`, not overwriting previous assets.

Implementation path:

1. Create `tools/create_blender_like_gizmo_asset.py`.
2. Export `public/assets/gizmo-v3-blender-like.glb`.
3. Add it to `public/assets/manifest.json`.
4. Preview with:

```text
http://127.0.0.1:5173/?asset=gizmo-v3-blender-like.glb
```

## Risk

The only meaningful risk is line thickness. Blender's own gizmo is rendered as a viewport overlay, so it can keep beautiful constant-pixel-width lines. A plain GLB mesh uses world units, so arcs may look too thick when zoomed in or too thin when zoomed out.

Mitigation:

- In the web prototype, scale the whole gizmo by camera distance.
- In OSG, either scale the gizmo root by camera distance or draw lines/arcs with overlay-style screen-space primitives.
