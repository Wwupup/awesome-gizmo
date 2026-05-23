# Blender MCP Gizmo Environment And Prototype Plan

## Goal

Build a Blender-authored transform gizmo for an eventual OpenSceneGraph application.

The recommended split is:

- Blender creates the visual asset: meshes, proportions, materials, colors, iconography.
- The runtime creates the interaction model: picking proxies, constrained drag math, transform updates.
- A temporary web prototype previews look and feel before integrating into the OSG codebase.

This keeps the final OSG integration honest: the web prototype is a viewing and interaction sandbox, not the source of truth for runtime architecture.

## Blender MCP Environment

`ahujasid/blender-mcp` has two pieces:

- `addon.py`: installed into Blender. It starts a socket server inside Blender.
- `blender-mcp`: an MCP stdio server, usually launched by `uvx blender-mcp`, which talks to the Blender addon.

Recommended Windows setup:

1. Install or locate Blender 3.0+.
2. Install Python 3.10+.
3. Install `uv` and `uvx`.
4. Download the latest `addon.py` from `ahujasid/blender-mcp`.
5. In Blender, open `Edit > Preferences > Add-ons > Install...`, select `addon.py`, then enable `Interface: Blender MCP`.
6. In the 3D viewport, press `N`, open the `BlenderMCP` side panel, and click `Connect to Claude`.
7. Configure the MCP client with `uvx blender-mcp`.

Current local setup status:

- Blender found at `D:\Softwares\Blender5.1\blender.exe`.
- `uv` and `uvx` installed at `C:\Users\wuwei\.local\bin`.
- BlenderMCP `addon.py` downloaded to `vendor/blender-mcp/addon.py`.
- The addon has been installed and enabled in Blender 5.1 user preferences.
- Codex MCP config has been added to `C:\Users\wuwei\.codex\config.toml`.
- A backup was saved at `C:\Users\wuwei\.codex\config.toml.bak-blender-mcp`.

Example MCP server config:

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["blender-mcp"],
      "env": {
        "DISABLE_TELEMETRY": "true"
      }
    }
  }
}
```

If your client runs on Windows and has trouble resolving `uvx`, use:

```json
{
  "mcpServers": {
    "blender": {
      "command": "cmd",
      "args": ["/c", "uvx", "blender-mcp"],
      "env": {
        "DISABLE_TELEMETRY": "true"
      }
    }
  }
}
```

## Environment Check

Run:

```powershell
python scripts/check_blender_mcp_env.py
```

For a deeper check:

```powershell
python scripts/check_blender_mcp_env.py --deep
```

Useful environment variables:

```powershell
$env:BLENDER_EXE = "C:\Path\To\Blender\blender.exe"
$env:BLENDER_MCP_ADDON = "C:\Path\To\addon.py"
$env:BLENDER_HOST = "localhost"
$env:BLENDER_PORT = "9876"
```

The default check is intentionally safe. It verifies executable discovery and whether the BlenderMCP socket is reachable. The deep check also runs Blender in background mode and sends a simple `get_scene_info` request over the socket.

## Gizmo Design

Recommended handle set:

- Translate X/Y/Z: colored arrows with slightly oversized invisible cylinders for picking.
- Rotate X/Y/Z: colored rings with invisible torus or segmented ring proxies.
- Plane XY/YZ/ZX: translucent corner plates for two-axis movement.
- Center handle: white or warm-metal sphere for free screen-plane movement.
- Hover state: increase brightness, edge glow, and line thickness.
- Active state: solo-highlight the dragged axis/plane/ring and fade non-active handles.

Keep geometry modular:

- `gizmo_visual_x_arrow`
- `gizmo_visual_y_arrow`
- `gizmo_visual_z_arrow`
- `gizmo_visual_rx_ring`
- `gizmo_pick_x_axis`
- `gizmo_pick_y_axis`
- `gizmo_pick_z_axis`
- etc.

This naming makes exported assets easier to map back to runtime handle IDs.

## Web Prototype Choice

Rust + wgpu is reasonable if the prototype is also meant to validate low-level interaction math, shader/material treatment, and future native rendering ideas. It is less reasonable if the immediate goal is fast visual iteration.

Recommended path:

- Start with Three.js for the first visual and UX prototype.
- Use Rust + wgpu only if you specifically want to test GPU pipeline details or share Rust math code with another native renderer.

Why Three.js first:

- Loads glTF/GLB from Blender with very little glue.
- Has mature raycasting, camera controls, material previews, and browser sharing.
- Lets you iterate on proportions, colors, hover/active states, and drag feel quickly.

Why Rust + wgpu later:

- Better for validating rendering architecture and explicit GPU resource handling.
- More similar to native-engine thinking.
- More setup cost for asset loading, picking, UI, camera controls, and debugging.

The final OSG implementation should not copy Three.js controls directly. It should copy the tested concepts:

- Handle IDs.
- Visual states.
- Picking proxies.
- Axis and plane constraint math.
- Rotation-plane projection math.
- Constant screen-size scaling policy.

## OSG Migration Notes

In OSG, use separate nodes for visual and picking layers:

- `osg::MatrixTransform` for the target transform.
- A gizmo root transform that follows the selected object.
- Visual children loaded from Blender export.
- Pick proxy children with stable names or custom `osg::UserData`.
- A `GUIEventHandler` for push/drag/release.
- Ray casting via `osgUtil::LineSegmentIntersector`.

On mouse down:

1. Pick a handle.
2. Cache selected object transform.
3. Cache gizmo basis vectors.
4. Cache initial ray intersection on the relevant axis/plane/ring.

On mouse drag:

1. Reconstruct the current world ray.
2. Compute constrained delta.
3. Apply delta to the cached start transform.
4. Update visual hover/active state.

On mouse release:

1. Commit the transform.
2. Restore idle visual state.
3. Emit undo/redo command if your application has command history.
