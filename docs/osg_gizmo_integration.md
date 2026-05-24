# OSG Gizmo Integration Guide

This document describes how to use the Blender-like no-scale gizmo in an
OpenSceneGraph application that uses the standard OpenGL coordinate convention.

Assumption:

- OSG world is standard OpenGL-style right-handed coordinates.
- `X` points right, `Y` points up, `Z` points out of the screen/view-space
  convention depending on camera, but world axes are used consistently by the
  application.
- The final runtime needs translation and rotation only. Scale handles are not
  required.

## Important Coordinate Note

Do not copy the Three.js prototype axis mapping into OSG.

The Three.js preview has extra `Y/Z` conversion because Blender exports glTF as
Y-up and Three.js loads it in a Y-up runtime. That conversion is only for the web
preview.

In OSG, use your application's native axis convention directly:

- `translate_x` -> `osg::Vec3d(1, 0, 0)`
- `translate_y` -> `osg::Vec3d(0, 1, 0)`
- `translate_z` -> `osg::Vec3d(0, 0, 1)`
- `rotate_x` -> rotation axis `osg::Vec3d(1, 0, 0)`
- `rotate_y` -> rotation axis `osg::Vec3d(0, 1, 0)`
- `rotate_z` -> rotation axis `osg::Vec3d(0, 0, 1)`

If you load the generated GLB/asset through a pipeline that changes up-axis,
apply that correction once at the asset root, not inside the drag math.

## Recommended Asset

Current preferred visual asset:

```text
public/assets/gizmo-v3-blender-like-r5.glb
```

The asset contains named visual meshes and hidden pick proxy meshes:

- `gizmo_visual_translate_x_axis`
- `gizmo_visual_translate_y_axis`
- `gizmo_visual_translate_z_axis`
- `gizmo_visual_translate_x_tip`
- `gizmo_visual_translate_y_tip`
- `gizmo_visual_translate_z_tip`
- `gizmo_visual_rotate_x_arc`
- `gizmo_visual_rotate_y_arc`
- `gizmo_visual_rotate_z_arc`
- `gizmo_visual_center_pivot`
- `gizmo_pick_translate_x`
- `gizmo_pick_translate_y`
- `gizmo_pick_translate_z`
- `gizmo_pick_rotate_x`
- `gizmo_pick_rotate_y`
- `gizmo_pick_rotate_z`
- `gizmo_pick_center_free_move`

In the final OSG implementation, the visible meshes may come from Blender, but
the pick proxies can also be generated in C++ for better control.

## Scene Graph Layout

Use a separate gizmo root that follows the selected object:

```text
scene
  selectedObjectTransform
    selectedObjectGeometry
  gizmoRoot
    gizmoVisualRoot
    gizmoPickRoot
```

Recommended node responsibilities:

- `selectedObjectTransform`: the actual editable object transform.
- `gizmoRoot`: follows selected object position and orientation.
- `gizmoVisualRoot`: visible lines, arrows, arcs, center pivot.
- `gizmoPickRoot`: invisible larger pick geometry.

Set stable names or custom user data on pick nodes:

```cpp
pickNode->setName("gizmo_pick_translate_y");
```

or attach a small user data object containing:

```text
handle = translate_y
kind = translate
axis = Y
```

## Constant Screen Size

A transform gizmo should stay roughly constant in screen size.

Each frame:

```cpp
double distance = (cameraPosition - gizmoWorldPosition).length();
double scale = distance * screenScaleFactor;
gizmoRoot->setMatrix(
    osg::Matrix::scale(scale, scale, scale) *
    osg::Matrix::rotate(selectedRotation) *
    osg::Matrix::translate(selectedPosition)
);
```

Start with:

```text
screenScaleFactor = 0.08 to 0.15
```

Tune visually.

If you want Blender-style overlay precision, render arcs/axes using line
geometry or screen-space overlay primitives instead of mesh cylinders.

## Rendering State

For a clean viewport-gizmo look:

- Disable lighting for colored axis/arc materials, or use emissive-like colors.
- Disable shadows.
- Prefer drawing after the selected object.
- Consider disabling depth test for the visual layer if you want always-visible
  handles.
- Keep pick proxies hidden from rendering but available to intersection tests.

Typical visual state:

```cpp
stateset->setMode(GL_LIGHTING, osg::StateAttribute::OFF);
stateset->setMode(GL_BLEND, osg::StateAttribute::ON);
stateset->setRenderingHint(osg::StateSet::TRANSPARENT_BIN);
```

For pick proxies:

```cpp
pickProxy->setNodeMask(PICK_MASK);
visualNode->setNodeMask(VISIBLE_MASK);
```

Use the intersector mask to pick only gizmo proxies when dragging.

## Picking

Use `osgUtil::LineSegmentIntersector` from mouse position.

Mouse down flow:

```text
1. Convert mouse screen coordinate to a world-space ray.
2. Intersect only `gizmoPickRoot`.
3. Find nearest hit with a `gizmo_pick_*` name.
4. Decode handle: translate_x, rotate_z, etc.
5. Cache selected object start transform.
6. Cache gizmo world origin and basis axes.
```

Do not use the beautiful visual arc/arrow meshes as the primary picking target.
They are too thin. Always use larger invisible proxies.

## Handle Model

Suggested enum:

```cpp
enum class GizmoHandle {
    None,
    TranslateX,
    TranslateY,
    TranslateZ,
    RotateX,
    RotateY,
    RotateZ,
    CenterFreeMove,
};
```

Axis lookup in standard OSG coordinates:

```cpp
osg::Vec3d axisForHandle(GizmoHandle h) {
    switch (h) {
    case GizmoHandle::TranslateX:
    case GizmoHandle::RotateX:
        return osg::Vec3d(1.0, 0.0, 0.0);
    case GizmoHandle::TranslateY:
    case GizmoHandle::RotateY:
        return osg::Vec3d(0.0, 1.0, 0.0);
    case GizmoHandle::TranslateZ:
    case GizmoHandle::RotateZ:
        return osg::Vec3d(0.0, 0.0, 1.0);
    default:
        return osg::Vec3d(0.0, 0.0, 0.0);
    }
}
```

For local-space mode, transform the axis by the selected object's rotation.
For world-space mode, use the axis directly.

## Translation Drag

On mouse down:

```text
origin = selected object world position
axis = X/Y/Z, optionally rotated by selected object rotation for local mode
startPosition = selected object position
startAxisT = closest parameter between mouse ray and constrained axis line
```

During mouse drag:

```text
currentAxisT = closest parameter between current mouse ray and same axis line
delta = axis * (currentAxisT - startAxisT)
newPosition = startPosition + delta
```

Closest-parameter helper:

```cpp
double closestAxisT(
    const osg::Vec3d& rayOrigin,
    const osg::Vec3d& rayDir,
    const osg::Vec3d& axisOrigin,
    const osg::Vec3d& axisDir
) {
    osg::Vec3d p13 = axisOrigin - rayOrigin;
    osg::Vec3d d1 = rayDir;
    osg::Vec3d d2 = axisDir;
    d1.normalize();
    d2.normalize();

    double d1343 = p13 * d2;
    double d4321 = d2 * d1;
    double d1321 = p13 * d1;
    double d4343 = d2 * d2;
    double d2121 = d1 * d1;
    double denom = d2121 * d4343 - d4321 * d4321;

    if (std::abs(denom) < 1e-8) {
        return 0.0;
    }

    return (d1343 * d4321 - d1321 * d4343) / denom;
}
```

This returns the ray parameter in the same convention as the Three.js prototype.
If your sign feels reversed, negate the final delta for that handle, not the
visual asset.

## Rotation Drag

On mouse down:

```text
origin = selected object world position
axis = X/Y/Z, optionally rotated by selected object rotation for local mode
startRotation = selected object rotation
startHit = ray-plane intersection with plane(origin, axis)
startAngle = angle around axis from origin to startHit
```

During mouse drag:

```text
currentHit = ray-plane intersection with plane(origin, axis)
currentAngle = angle around axis from origin to currentHit
deltaAngle = currentAngle - startAngle
deltaRotation = quat(axis, deltaAngle)
newRotation = deltaRotation * startRotation
```

Plane hit:

```cpp
bool intersectPlane(
    const osg::Vec3d& rayOrigin,
    const osg::Vec3d& rayDir,
    const osg::Vec3d& planePoint,
    const osg::Vec3d& planeNormal,
    osg::Vec3d& hit
) {
    double denom = planeNormal * rayDir;
    if (std::abs(denom) < 1e-8) {
        return false;
    }

    double t = ((planePoint - rayOrigin) * planeNormal) / denom;
    hit = rayOrigin + rayDir * t;
    return true;
}
```

Angle around axis:

```cpp
double angleOnPlane(
    const osg::Vec3d& point,
    const osg::Vec3d& origin,
    const osg::Vec3d& axis
) {
    osg::Vec3d normal = axis;
    normal.normalize();

    osg::Vec3d ref = std::abs(normal * osg::Vec3d(0, 0, 1)) > 0.9
        ? osg::Vec3d(1, 0, 0)
        : osg::Vec3d(0, 0, 1);

    osg::Vec3d u = ref ^ normal;
    u.normalize();
    osg::Vec3d v = normal ^ u;
    v.normalize();

    osg::Vec3d d = point - origin;
    d.normalize();

    return std::atan2(d * v, d * u);
}
```

Rotation application:

```cpp
osg::Quat delta(deltaAngle, axis);
osg::Quat newRotation = delta * startRotation;
```

If your app stores transforms as matrices:

```cpp
osg::Matrixd m =
    osg::Matrixd::rotate(newRotation) *
    osg::Matrixd::translate(newPosition);
```

Adjust order if your transform stack uses a different convention.

## Center Free Move

For `gizmo_pick_center_free_move`, use a view-facing plane:

```text
plane origin = selected object world position
plane normal = camera forward direction
```

On mouse down, intersect the ray with this plane and cache the hit.
On drag, intersect again and apply:

```text
newPosition = startPosition + (currentHit - startHit)
```

This matches common DCC behavior for center drag.

## Hover And Active State

Recommended visual states:

- idle: all handles visible at normal opacity
- hover: hovered handle brighter and slightly thicker/larger
- active: active handle bright, all unrelated handles faded

Keep state changes runtime-driven. Do not create separate Blender assets for
hover/active unless the art direction requires it.

## Undo/Redo

Do not directly mutate the final transform as an irreversible operation.

Recommended:

```text
mouse down: create pending transform command
drag: update preview transform
mouse up: commit command
escape/cancel: restore cached start transform
```

## Practical OSG Integration Checklist

1. Load or generate the visual gizmo.
2. Create hidden pick proxies with stable `gizmo_pick_*` names.
3. Add `GizmoEventHandler : osgGA::GUIEventHandler`.
4. On `PUSH`, pick handle and cache start transform.
5. On `DRAG`, apply constrained translation or rotation.
6. On `RELEASE`, commit transform and clear active handle.
7. Scale `gizmoRoot` by camera distance each frame.
8. Keep Three.js Y-up conversion out of OSG math.

## Common Pitfalls

- Using thin visual meshes for picking. Use larger invisible pick proxies.
- Copying the Three.js Y/Z axis conversion into OSG. Do not do this unless your
  OSG asset import path introduces the same conversion.
- Updating deltas from the continuously changing transform instead of the cached
  mouse-down transform. This causes drift.
- Forgetting local-vs-world transform mode. Decide explicitly.
- Letting depth testing hide the gizmo behind the selected object when the user
  needs to drag it.
- Making the gizmo world-size fixed. It should be screen-size stable.

