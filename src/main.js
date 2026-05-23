import "./styles.css";

import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

const canvas = document.querySelector("#scene");
const modeEl = document.querySelector("#mode");
const handleEl = document.querySelector("#handle");
const locationEl = document.querySelector("#location");
const rotationEl = document.querySelector("#rotation");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color("#10141c");
scene.fog = new THREE.Fog("#10141c", 7, 15);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.01, 100);
camera.position.set(4.6, -5.4, 3.2);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 0, 0.45);

const key = new THREE.DirectionalLight("#ffffff", 2.2);
key.position.set(4, -3, 6);
scene.add(key);
scene.add(new THREE.HemisphereLight("#cad8ff", "#17202d", 1.6));

const grid = new THREE.GridHelper(7, 28, "#2a3445", "#1c2534");
grid.rotation.x = Math.PI / 2;
scene.add(grid);

const target = new THREE.Group();
target.name = "demo_target_transform";
scene.add(target);

const cube = new THREE.Mesh(
  new THREE.BoxGeometry(0.72, 0.72, 0.72),
  new THREE.MeshStandardMaterial({
    color: "#d7dde8",
    roughness: 0.34,
    metalness: 0.25,
    transparent: true,
    opacity: 0.72,
  }),
);
target.add(cube);

const edge = new THREE.LineSegments(
  new THREE.EdgesGeometry(cube.geometry),
  new THREE.LineBasicMaterial({ color: "#ffffff", transparent: true, opacity: 0.55 }),
);
target.add(edge);

const gizmo = new THREE.Group();
gizmo.name = "gizmo_runtime_root";
target.add(gizmo);

const pointer = new THREE.Vector2();
const raycaster = new THREE.Raycaster();
const pickables = [];
const visualMaterials = new Map();
const state = {
  hovered: null,
  active: null,
  drag: null,
};

// Blender exports Z-up assets to glTF/Three's Y-up space. The visible gizmo
// handles keep Blender-style semantic names, so interaction axes need this
// semantic-to-Three conversion:
//   gizmo X -> Three +X
//   gizmo Y translation -> Three +Z
//   gizmo Z translation -> Three -Y
// Rotation Y/Z keep the previous handedness because their drag directions
// match the visible handles in the prototype.
const axisMap = {
  translate_x: new THREE.Vector3(1, 0, 0),
  translate_y: new THREE.Vector3(0, 0, 1),
  translate_z: new THREE.Vector3(0, -1, 0),
  rotate_x: new THREE.Vector3(1, 0, 0),
  rotate_y: new THREE.Vector3(0, 0, -1),
  rotate_z: new THREE.Vector3(0, 1, 0),
};

const params = new URLSearchParams(window.location.search);
const loader = new GLTFLoader();

async function resolveAssetName() {
  if (params.get("asset")) return params.get("asset");
  try {
    const response = await fetch("/assets/manifest.json");
    const manifest = await response.json();
    return manifest.default ?? "gizmo-v3-blender-like.glb";
  } catch {
    return "gizmo-v3-blender-like.glb";
  }
}

resolveAssetName().then((assetName) => loader.load(`/assets/${assetName}`, (gltf) => {
  gizmo.add(gltf.scene);
  gltf.scene.traverse((obj) => {
    if (!obj.isMesh) return;

    const isPick = obj.name.startsWith("gizmo_pick_");
    const handle = obj.name.replace(/^gizmo_pick_/, "").replace(/_mesh$/, "");
    if (isPick) {
      obj.userData.handle = handle;
      obj.visible = false;
      pickables.push(obj);
      return;
    }

    obj.castShadow = false;
    obj.receiveShadow = false;
    if (obj.material) {
      obj.material = obj.material.clone();
      obj.material.transparent = true;
      obj.material.depthWrite = obj.material.opacity > 0.9;
      obj.renderOrder = obj.name.includes("_ring") ? 2 : obj.name.includes("_plane") ? 1 : 0;
      const baseOpacity = obj.name.includes("_ring")
        ? Math.min(obj.material.opacity, 0.42)
        : obj.name.includes("_arc")
          ? Math.min(obj.material.opacity, obj.name.includes("view") ? 0.58 : 0.72)
          : obj.name.includes("_plane")
          ? Math.min(obj.material.opacity, 0.16)
          : obj.material.opacity;
      obj.material.opacity = baseOpacity;
      visualMaterials.set(obj.uuid, {
        material: obj.material,
        color: obj.material.color.clone(),
        emissive: obj.material.emissive?.clone() ?? new THREE.Color(0x000000),
        opacity: baseOpacity,
      });
    }
  });
  applyVisualState();
}));

function updatePointer(event) {
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -(((event.clientY - rect.top) / rect.height) * 2 - 1);
}

function pickHandle() {
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, true);
  return hits[0]?.object?.userData?.handle ?? null;
}

function setHover(handle) {
  if (state.hovered === handle || state.active) return;
  state.hovered = handle;
  applyVisualState();
}

function materialForHandleName(name) {
  if (name.includes("rotate_x")) return "rotate_x";
  if (name.includes("rotate_y")) return "rotate_y";
  if (name.includes("rotate_z")) return "rotate_z";
  if (name.includes("translate_x") || name.includes("red_x")) return "translate_x";
  if (name.includes("translate_y") || name.includes("green_y")) return "translate_y";
  if (name.includes("translate_z") || name.includes("blue_z")) return "translate_z";
  if (name.includes("plane_xy")) return "translate_z";
  if (name.includes("plane_yz")) return "translate_x";
  if (name.includes("plane_zx")) return "translate_y";
  if (name.includes("center_pivot") || name.includes("center_dot")) return "center_free_move";
  return "";
}

function applyVisualState() {
  gizmo.traverse((obj) => {
    if (!obj.isMesh || obj.name.startsWith("gizmo_pick_")) return;
    const record = visualMaterials.get(obj.uuid);
    if (!record) return;

    const handleKey = materialForHandleName(obj.name);
    const highlighted = state.active === handleKey || (!state.active && state.hovered === handleKey);
    const faded = state.active && state.active !== handleKey;
    const quietPlane = obj.name.includes("_plane") && !highlighted && !state.active;
    const quietRing = (obj.name.includes("_ring") || obj.name.includes("_arc")) && !highlighted && !state.active;
    const viewRing = obj.name.includes("rotate_view");
    obj.material.color.copy(record.color);
    obj.material.opacity = faded
      ? record.opacity * (viewRing ? 0.55 : 0.18)
      : highlighted
        ? Math.min(1, record.opacity * 2.2 + 0.18)
        : quietPlane
          ? record.opacity * 0.58
          : quietRing
            ? record.opacity * 0.82
            : record.opacity;
    if (obj.material.emissive) {
      obj.material.emissive.copy(record.color).multiplyScalar(highlighted ? 0.72 : viewRing ? 0.035 : quietRing ? 0.08 : 0.025);
    }
    obj.scale.setScalar(highlighted ? 1.045 : 1.0);
  });
}

function pointerRay() {
  raycaster.setFromCamera(pointer, camera);
  return raycaster.ray.clone();
}

function closestAxisT(ray, origin, axis) {
  const p13 = origin.clone().sub(ray.origin);
  const d1 = ray.direction.clone().normalize();
  const d2 = axis.clone().normalize();
  const d1343 = p13.dot(d2);
  const d4321 = d2.dot(d1);
  const d1321 = p13.dot(d1);
  const d4343 = d2.dot(d2);
  const d2121 = d1.dot(d1);
  const denom = d2121 * d4343 - d4321 * d4321;
  if (Math.abs(denom) < 1e-5) return 0;
  return (d1343 * d4321 - d1321 * d4343) / denom;
}

function planeHit(ray, point, normal) {
  const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal.clone().normalize(), point);
  const out = new THREE.Vector3();
  return ray.intersectPlane(plane, out) ? out : null;
}

function angleOnPlane(point, origin, axis) {
  const normal = axis.clone().normalize();
  const ref = Math.abs(normal.dot(new THREE.Vector3(0, 0, 1))) > 0.9
    ? new THREE.Vector3(1, 0, 0)
    : new THREE.Vector3(0, 0, 1);
  const u = ref.clone().cross(normal).normalize();
  const v = normal.clone().cross(u).normalize();
  const delta = point.clone().sub(origin).normalize();
  return Math.atan2(delta.dot(v), delta.dot(u));
}

function beginDrag(handle) {
  const normalized = handle.replace(/_mesh$/, "");
  const kind = normalized.startsWith("rotate") ? "rotate" : "translate";
  const origin = target.position.clone();
  const baseAxis = axisMap[normalized]?.clone();
  if (!baseAxis) return;
  const axis = baseAxis.applyQuaternion(target.quaternion).normalize();

  const ray = pointerRay();
  const start = {
    handle: normalized,
    kind,
    origin,
    axis,
    startPosition: target.position.clone(),
    startQuaternion: target.quaternion.clone(),
  };

  if (kind === "translate") {
    start.axisT = closestAxisT(ray, origin, axis);
  } else {
    const hit = planeHit(ray, origin, axis);
    if (!hit) return;
    start.angle = angleOnPlane(hit, origin, axis);
  }

  state.active = normalized;
  state.drag = start;
  controls.enabled = false;
  applyVisualState();
}

function updateDrag() {
  if (!state.drag) return;
  const ray = pointerRay();
  const drag = state.drag;

  if (drag.kind === "translate") {
    const t = closestAxisT(ray, drag.origin, drag.axis);
    const delta = drag.axis.clone().multiplyScalar(t - drag.axisT);
    target.position.copy(drag.startPosition).add(delta);
  } else {
    const hit = planeHit(ray, drag.origin, drag.axis);
    if (!hit) return;
    const angle = angleOnPlane(hit, drag.origin, drag.axis);
    const delta = angle - drag.angle;
    const q = new THREE.Quaternion().setFromAxisAngle(drag.axis, delta);
    target.quaternion.copy(drag.startQuaternion).premultiply(q);
  }
  updateHud();
}

function endDrag() {
  state.active = null;
  state.drag = null;
  controls.enabled = true;
  applyVisualState();
}

function updateHud() {
  const euler = new THREE.Euler().setFromQuaternion(target.quaternion, "XYZ");
  modeEl.textContent = state.active ? "dragging" : state.hovered ? "hover" : "idle";
  handleEl.textContent = state.active ?? state.hovered ?? "none";
  const semanticPosition = [target.position.x, target.position.z, -target.position.y];
  locationEl.textContent = semanticPosition
    .map((value) => value.toFixed(2))
    .join(", ");
  rotationEl.textContent = [euler.x, euler.y, euler.z]
    .map((value) => THREE.MathUtils.radToDeg(value).toFixed(0))
    .join(", ");
}

window.addEventListener("pointermove", (event) => {
  updatePointer(event);
  if (state.drag) {
    updateDrag();
  } else {
    setHover(pickHandle());
  }
  updateHud();
});

window.addEventListener("pointerdown", (event) => {
  updatePointer(event);
  const handle = pickHandle();
  if (handle) beginDrag(handle);
  updateHud();
});

window.addEventListener("pointerup", endDrag);
window.addEventListener("pointercancel", endDrag);

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

function animate() {
  requestAnimationFrame(animate);
  controls.update();

  const distance = camera.position.distanceTo(target.position);
  gizmo.scale.setScalar(distance * 0.205);

  renderer.render(scene, camera);
}

updateHud();
animate();
