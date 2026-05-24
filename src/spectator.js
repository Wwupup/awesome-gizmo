import "./spectator.css";

import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const MODELS = [
  {
    id: "proxy",
    label: "Proxy - recommended",
    file: "Meshy_AI_Steampunk_Explorer_0523120712_texture_proxy.glb",
    size: "1.16 MB",
    triangles: "~26.9k",
    notes: "Best choice for spectator position markers and distant viewport context.",
  },
  {
    id: "low",
    label: "Low",
    file: "Meshy_AI_Steampunk_Explorer_0523120712_texture_low.glb",
    size: "3.26 MB",
    triangles: "~78.2k",
    notes: "Use when the camera may come closer to the spectator placeholder.",
  },
  {
    id: "medium",
    label: "Medium",
    file: "Meshy_AI_Steampunk_Explorer_0523120712_texture_medium.glb",
    size: "6.15 MB",
    triangles: "~171k",
    notes: "Higher visual quality, still much lighter than the source high-poly model.",
  },
  {
    id: "original",
    label: "Original high-poly",
    file: "Meshy_AI_Steampunk_Explorer_0523120712_texture.glb",
    size: "45.7 MB",
    triangles: "~488k",
    notes: "Reference only. Too heavy for routine spectator placeholder usage.",
  },
];

const canvas = document.querySelector("#scene");
const select = document.querySelector("#model-select");
const frameButton = document.querySelector("#frame-button");
const rotateButton = document.querySelector("#rotate-button");
const fileEl = document.querySelector("#file");
const sizeEl = document.querySelector("#size");
const trianglesEl = document.querySelector("#triangles");
const boundsEl = document.querySelector("#bounds");
const notesEl = document.querySelector("#notes");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
scene.background = new THREE.Color("#0f141b");
scene.fog = new THREE.Fog("#0f141b", 12, 34);

const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.01, 200);
camera.position.set(2.8, -4.6, 2.2);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 0, 1.0);

const root = new THREE.Group();
scene.add(root);

const grid = new THREE.GridHelper(8, 32, "#2d394a", "#1b2431");
grid.rotation.x = Math.PI / 2;
scene.add(grid);

scene.add(new THREE.HemisphereLight("#d9e8ff", "#1a1c22", 2.2));

const key = new THREE.DirectionalLight("#fff4df", 2.6);
key.position.set(3.5, -4.5, 6);
scene.add(key);

const rim = new THREE.DirectionalLight("#83b7ff", 1.6);
rim.position.set(-4, 3, 4);
scene.add(rim);

const loader = new GLTFLoader();
let currentModel = null;
let autoRotate = true;

for (const model of MODELS) {
  const option = document.createElement("option");
  option.value = model.id;
  option.textContent = model.label;
  select.append(option);
}

const params = new URLSearchParams(window.location.search);
select.value = params.get("lod") ?? "proxy";

function modelById(id) {
  return MODELS.find((model) => model.id === id) ?? MODELS[0];
}

function disposeObject(object) {
  object.traverse((child) => {
    if (!child.isMesh) return;
    child.geometry?.dispose();
    const materials = Array.isArray(child.material) ? child.material : [child.material];
    for (const material of materials) {
      if (!material) continue;
      for (const value of Object.values(material)) {
        if (value?.isTexture) value.dispose();
      }
      material.dispose();
    }
  });
}

function estimateTriangles(object) {
  let triangles = 0;
  object.traverse((child) => {
    if (!child.isMesh || !child.geometry) return;
    const geometry = child.geometry;
    if (geometry.index) {
      triangles += geometry.index.count / 3;
    } else {
      triangles += geometry.attributes.position.count / 3;
    }
  });
  return Math.round(triangles);
}

function fitToView(object) {
  const box = new THREE.Box3().setFromObject(object);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const maxDim = Math.max(size.x, size.y, size.z) || 1;
  const fov = THREE.MathUtils.degToRad(camera.fov);
  const distance = maxDim / (2 * Math.tan(fov / 2)) * 1.45;
  const direction = new THREE.Vector3(0.55, -0.78, 0.42).normalize();

  controls.target.copy(center);
  camera.position.copy(center).add(direction.multiplyScalar(distance));
  camera.near = Math.max(distance / 100, 0.01);
  camera.far = distance * 100;
  camera.updateProjectionMatrix();
  controls.update();

  boundsEl.textContent = `${size.x.toFixed(2)} x ${size.y.toFixed(2)} x ${size.z.toFixed(2)}`;
}

async function loadModel(id) {
  const model = modelById(id);
  select.disabled = true;
  notesEl.textContent = "Loading...";

  if (currentModel) {
    root.remove(currentModel);
    disposeObject(currentModel);
    currentModel = null;
  }

  const gltf = await loader.loadAsync(`/assets/${model.file}`);
  currentModel = gltf.scene;
  currentModel.name = `spectator_${model.id}`;

  currentModel.traverse((child) => {
    if (!child.isMesh) return;
    child.castShadow = false;
    child.receiveShadow = false;
    const materials = Array.isArray(child.material) ? child.material : [child.material];
    for (const material of materials) {
      if (!material) continue;
      material.side = THREE.DoubleSide;
      material.needsUpdate = true;
    }
  });

  root.add(currentModel);
  fitToView(currentModel);

  const measuredTriangles = estimateTriangles(currentModel);
  fileEl.textContent = model.file;
  sizeEl.textContent = model.size;
  trianglesEl.textContent = `${model.triangles} measured ${measuredTriangles.toLocaleString()}`;
  notesEl.textContent = model.notes;
  select.disabled = false;

  const url = new URL(window.location.href);
  url.searchParams.set("lod", model.id);
  window.history.replaceState({}, "", url);
}

select.addEventListener("change", () => {
  loadModel(select.value).catch((error) => {
    notesEl.textContent = `Failed to load model: ${error.message}`;
    select.disabled = false;
  });
});

frameButton.addEventListener("click", () => {
  if (currentModel) fitToView(currentModel);
});

rotateButton.addEventListener("click", () => {
  autoRotate = !autoRotate;
  rotateButton.setAttribute("aria-pressed", String(autoRotate));
  rotateButton.textContent = autoRotate ? "Auto Rotate" : "Manual Orbit";
});

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

function animate() {
  requestAnimationFrame(animate);
  if (currentModel && autoRotate) {
    currentModel.rotation.z += 0.004;
  }
  controls.update();
  renderer.render(scene, camera);
}

loadModel(select.value).catch((error) => {
  notesEl.textContent = `Failed to load model: ${error.message}`;
  select.disabled = false;
});
animate();
