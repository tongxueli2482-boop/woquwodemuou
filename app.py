from flask import Flask, request, render_template_string, send_from_directory
import os
import subprocess
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
GENERATED_FOLDER = os.path.join(BASE_DIR, "generated")
PATTERN_FOLDER = os.path.join(BASE_DIR, "patterns")
TRIPOSR_DIR = r"C:\Users\tongxueli\Desktop\ai_3d\TripoSR"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GENERATED_FOLDER, exist_ok=True)
os.makedirs(PATTERN_FOLDER, exist_ok=True)


def make_cutout(input_path, output_path):
    try:
        from rembg import remove
        with open(input_path, "rb") as f:
            data = f.read()
        result = remove(data)
        with open(output_path, "wb") as f:
            f.write(result)
        return True, None
    except Exception as e:
        return False, str(e)


HTML = r'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>药发木偶 3D 生成系统</title>
    <style>
        body {
            margin: 0;
            font-family: Arial, "Microsoft YaHei", sans-serif;
            background: #eef3fb;
        }
        .page {
            display: grid;
            grid-template-columns: 390px 1fr;
            min-height: 100vh;
        }
        .left {
            background: white;
            padding: 20px;
            border-right: 1px solid #ddd;
            overflow-y: auto;
        }
        .right {
            position: relative;
            min-height: 100vh;
        }
        h1 { margin: 0 0 12px 0; font-size: 24px; }
        h2 { font-size: 17px; margin: 18px 0 10px 0; }
        p { line-height: 1.7; color: #444; }
        .card {
            margin-top: 14px;
            background: #fafafa;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 14px;
        }
        .upload-box {
            border: 2px dashed #bfd0ea;
            border-radius: 14px;
            background: #fbfdff;
            padding: 14px;
        }
        input[type="file"] { width: 100%; margin: 10px 0; }
        .action-row { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
        button.main-btn, .download-btn {
            border: none;
            background: #2563eb;
            color: white;
            border-radius: 12px;
            padding: 10px 16px;
            cursor: pointer;
            font-size: 14px;
            text-decoration: none;
            display: inline-block;
        }
        .download-btn {
            background: #475569;
        }
        .row-wrap { display: flex; flex-wrap: wrap; gap: 8px; }
        .ctrl-btn, .float-btn, .mini-btn {
            background: #e2e8f0;
            color: #1e293b;
            border-radius: 10px;
            padding: 8px 12px;
            cursor: pointer;
            border: none;
            font-size: 13px;
        }
        .ctrl-btn:hover, .float-btn:hover, .mini-btn:hover { background: #cbd5e1; }
        .status, .warn, .ok {
            margin-top: 12px;
            padding: 10px;
            border-radius: 12px;
            line-height: 1.6;
            white-space: pre-wrap;
            font-size: 14px;
        }
        .status { background: #eff6ff; border: 1px solid #bfdbfe; color: #1e3a8a; }
        .warn { background: #fff7ed; border: 1px solid #fed7aa; color: #9a3412; }
        .ok { background: #ecfdf5; border: 1px solid #bbf7d0; color: #166534; }
        .note {
            margin-top: 12px;
            padding: 10px;
            border-radius: 12px;
            background: #f8fafc;
            border: 1px solid #dbe4f0;
            color: #475569;
            font-size: 13px;
            line-height: 1.6;
        }
        .preview-mini-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            align-items: flex-start;
        }
        .preview-mini-box {
            width: 112px;
            flex: 0 0 auto;
            background: white;
            border: 1px solid #ddd;
            border-radius: 12px;
            padding: 8px;
        }
        .preview-mini-box h3 {
            margin: 0 0 6px 0;
            font-size: 12px;
        }
        .preview-mini-inner {
            width: 100%;
            height: 96px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            border-radius: 8px;
            background:
                linear-gradient(45deg, #f1f5f9 25%, transparent 25%) -8px 0/16px 16px,
                linear-gradient(-45deg, #f1f5f9 25%, transparent 25%) -8px 0/16px 16px,
                linear-gradient(45deg, transparent 75%, #f1f5f9 75%) -8px 0/16px 16px,
                linear-gradient(-45deg, transparent 75%, #f1f5f9 75%) -8px 0/16px 16px,
                #ffffff;
        }
        .preview-mini-box img {
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
            display: block;
        }
        #viewer { width: 100%; height: 100vh; display: block; }
        .tip {
            position: absolute;
            left: 18px;
            bottom: 18px;
            background: rgba(255,255,255,.92);
            padding: 10px 12px;
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(0,0,0,.08);
            line-height: 1.6;
            font-size: 12px;
            color: #333;
            z-index: 5;
        }
        .floating-panel, .action-window, .joint-ref-window {
            position: fixed;
            right: 18px;
            background: rgba(255,255,255,.96);
            backdrop-filter: blur(10px);
            border: 1px solid #dbe4f0;
            border-radius: 16px;
            box-shadow: 0 12px 28px rgba(0,0,0,.10);
            overflow: hidden;
            z-index: 30;
        }
        .floating-panel {
            top: 18px;
            width: 300px;
            padding: 14px;
        }
        .floating-panel h3 { margin: 0 0 10px 0; font-size: 15px; }
        .floating-panel .group { margin-bottom: 14px; }
        .floating-panel .mini-row { display:flex; flex-wrap:wrap; gap:8px; }
        .action-window {
            top: 380px;
            width: 300px;
            height: 230px;
            display: flex;
            flex-direction: column;
        }
        .joint-ref-window {
            top: 628px;
            width: 300px;
        }
        .window-header {
            padding: 10px 12px 8px;
            font-size: 14px;
            font-weight: 700;
            color: #111827;
            background: #f8fafc;
            border-bottom: 1px solid #e5e7eb;
        }
        .window-controls {
            display:flex; flex-wrap:wrap; gap:8px; margin-top:8px;
        }
        #actionViewer { flex: 1; width: 100%; min-height: 0; }
        .joint-ref-body { padding: 10px; }
        .joint-ref-caption { margin-top: 8px; font-size: 12px; line-height: 1.5; color:#475569; }
        @media (max-height: 900px) {
            .action-window { top: 350px; height: 210px; }
            .joint-ref-window { top: 578px; }
        }
    </style>

    <script type="importmap">
    {
      "imports": {
        "three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
        "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"
      }
    }
    </script>
</head>
<body>
<div class="page">
    <div class="left">
        <h1>药发木偶 3D 生成系统</h1>
        <p>当前阶段：上传图片 → AI生成OBJ → 网页旋转查看真实模型 → 一键添加纹样与服饰。</p>

        <div class="card">
            <h2>上传图片</h2>
            <form action="/upload" method="post" enctype="multipart/form-data">
                <div class="upload-box">
                    <label>上传一张主体清晰的图片：</label>
                    <input type="file" name="image" accept=".jpg,.jpeg,.png" required>
                    <div class="action-row">
                        <button class="main-btn" type="submit">开始生成 3D</button>
                        {% if export_url %}
                        <a class="download-btn" href="{{ export_url }}" download>导出模型 OBJ</a>
                        {% else %}
                        <a class="download-btn" href="javascript:void(0)" style="opacity:.45; pointer-events:none;">导出模型 OBJ</a>
                        {% endif %}
                    </div>
                </div>
            </form>

            {% if status %}
            <div class="status">{{ status }}</div>
            {% endif %}
            {% if error %}
            <div class="warn">{{ error }}</div>
            {% endif %}
            {% if success %}
            <div class="ok">{{ success }}</div>
            {% endif %}

            <div class="note">
                这版重点：<br>
                1. 模型改成淡灰色。<br>
                2. 纹样直接贴在模型表面，不再出现漂浮图片板。<br>
                3. 人物微调窗口放到右上。<br>
                4. 动作预览与关节拆分参考都固定在右侧。
            </div>
        </div>

        {% if preview_image or cutout_image %}
        <div class="card">
            <h2>图像预览</h2>
            <div class="preview-mini-wrap">
                {% if preview_image %}
                <div class="preview-mini-box">
                    <h3>原图</h3>
                    <div class="preview-mini-inner">
                        <img src="{{ preview_image }}" alt="原图">
                    </div>
                </div>
                {% endif %}

                {% if cutout_image %}
                <div class="preview-mini-box">
                    <h3>主体抠图</h3>
                    <div class="preview-mini-inner">
                        <img src="{{ cutout_image }}" alt="主体抠图结果">
                    </div>
                </div>
                {% endif %}
            </div>
        </div>
        {% endif %}

        <div class="card">
            <h2>头冠样式</h2>
            <div class="row-wrap">
                <button class="ctrl-btn" type="button" onclick="window.applyCrown('none')">无头冠</button>
                <button class="ctrl-btn" type="button" onclick="window.applyCrown('qingyi')">青衣冠</button>
                <button class="ctrl-btn" type="button" onclick="window.applyCrown('fenhong')">粉绒冠</button>
                <button class="ctrl-btn" type="button" onclick="window.applyCrown('heiyi')">黑翎冠</button>
                <button class="ctrl-btn" type="button" onclick="window.applyCrown('zizhu')">紫珠冠</button>
            </div>
        </div>

        <div class="card">
            <h2>服饰纹样</h2>
            <div class="row-wrap">
                <button class="ctrl-btn" type="button" onclick="window.applyPattern('none')">无纹样</button>
                <button class="ctrl-btn" type="button" onclick="window.applyPattern('huiwen')">回纹</button>
                <button class="ctrl-btn" type="button" onclick="window.applyPattern('yunwen')">云纹</button>
                <button class="ctrl-btn" type="button" onclick="window.applyPattern('ruyiwen')">如意纹</button>
            </div>
        </div>
    </div>

    <div class="right">
        <canvas id="viewer"></canvas>
        <div class="tip">
            鼠标左键拖动旋转<br>
            鼠标滚轮缩放<br>
            模型默认淡灰色，纹样直接附着在模型表面
        </div>

        <div class="floating-panel">
            <div class="group">
                <h3>头冠位置微调</h3>
                <div class="mini-row">
                    <button class="float-btn" type="button" onclick="window.moveCrown(0, 0.03, 0)">上</button>
                    <button class="float-btn" type="button" onclick="window.moveCrown(0, -0.03, 0)">下</button>
                    <button class="float-btn" type="button" onclick="window.moveCrown(0, 0, 0.03)">前</button>
                    <button class="float-btn" type="button" onclick="window.moveCrown(0, 0, -0.03)">后</button>
                    <button class="float-btn" type="button" onclick="window.moveCrown(-0.03, 0, 0)">左</button>
                    <button class="float-btn" type="button" onclick="window.moveCrown(0.03, 0, 0)">右</button>
                </div>
                <div class="mini-row" style="margin-top:8px;">
                    <button class="float-btn" type="button" onclick="window.scaleCrown(1.08)">放大</button>
                    <button class="float-btn" type="button" onclick="window.scaleCrown(0.92)">缩小</button>
                    <button class="float-btn" type="button" onclick="window.rotateCrownY(-0.10)">冠左转</button>
                    <button class="float-btn" type="button" onclick="window.rotateCrownY(0.10)">冠右转</button>
                    <button class="float-btn" type="button" onclick="window.rotateCrownZ(-0.10)">冠左倾</button>
                    <button class="float-btn" type="button" onclick="window.rotateCrownZ(0.10)">冠右倾</button>
                    <button class="float-btn" type="button" onclick="window.resetCrownAdjust()">重置头冠</button>
                </div>
            </div>

            <div class="group">
                <h3>人物微调</h3>
                <div class="mini-row">
                    <button class="float-btn" type="button" onclick="window.rotateModelY(-0.2)">人物左转</button>
                    <button class="float-btn" type="button" onclick="window.rotateModelY(0.2)">人物右转</button>
                    <button class="float-btn" type="button" onclick="window.rotateModelZ(-0.2)">人物左倾</button>
                    <button class="float-btn" type="button" onclick="window.rotateModelZ(0.2)">人物右倾</button>
                    <button class="float-btn" type="button" onclick="window.rotateModelX(-0.2)">人物前翻</button>
                    <button class="float-btn" type="button" onclick="window.rotateModelX(0.2)">人物后翻</button>
                    <button class="float-btn" type="button" onclick="window.resetModelRotation()">重置人物</button>
                </div>
            </div>
        </div>

        <div class="action-window">
            <div class="window-header">
                人物模型动作预览
                <div class="window-controls">
                    <button class="mini-btn" type="button" onclick="window.playNod()">点头</button>
                    <button class="mini-btn" type="button" onclick="window.playElbow()">手肘</button>
                    <button class="mini-btn" type="button" onclick="window.playLoop()">循环</button>
                    <button class="mini-btn" type="button" onclick="window.stopMiniAnim()">停止</button>
                </div>
            </div>
            <div id="actionViewer"></div>
        </div>

        <div class="joint-ref-window">
            <div class="window-header">关节拆分参考图</div>
            <div class="joint-ref-body">
                <svg viewBox="0 0 220 180" width="100%" height="150" xmlns="http://www.w3.org/2000/svg">
                    <rect width="220" height="180" rx="12" fill="#f8fbff"/>
                    <circle cx="110" cy="34" r="18" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <rect x="85" y="56" width="50" height="58" rx="14" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <rect x="56" y="62" width="22" height="38" rx="10" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <rect x="142" y="62" width="22" height="38" rx="10" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <rect x="56" y="104" width="20" height="34" rx="9" fill="#e5e7eb" stroke="#64748b" stroke-width="2"/>
                    <rect x="144" y="104" width="20" height="34" rx="9" fill="#e5e7eb" stroke="#64748b" stroke-width="2"/>
                    <rect x="92" y="116" width="18" height="40" rx="9" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <rect x="110" y="116" width="18" height="40" rx="9" fill="#d9dde5" stroke="#64748b" stroke-width="2"/>
                    <line x1="92" y1="52" x2="128" y2="52" stroke="#ef4444" stroke-width="3" stroke-dasharray="5 4"/>
                    <line x1="54" y1="101" x2="78" y2="101" stroke="#2563eb" stroke-width="3" stroke-dasharray="5 4"/>
                    <line x1="142" y1="101" x2="166" y2="101" stroke="#2563eb" stroke-width="3" stroke-dasharray="5 4"/>
                    <text x="133" y="46" font-size="11" fill="#ef4444">头部可拆</text>
                    <text x="10" y="96" font-size="11" fill="#2563eb">左肘</text>
                    <text x="172" y="96" font-size="11" fill="#2563eb">右肘</text>
                </svg>
                <div class="joint-ref-caption">参考拆分：头部单独拆分，左右手臂在手肘位置分成上下两段。</div>
            </div>
        </div>
    </div>
</div>

<script type="module">
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";

const canvas = document.getElementById("viewer");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf3f7ff);

const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
camera.position.set(0, 1.8, 4.4);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotate = false;

scene.add(new THREE.AmbientLight(0xffffff, 1.45));
const dir1 = new THREE.DirectionalLight(0xffffff, 1.4);
dir1.position.set(5, 8, 6);
scene.add(dir1);
const dir2 = new THREE.DirectionalLight(0xffffff, 0.9);
dir2.position.set(-5, 4, -5);
scene.add(dir2);
const hemi = new THREE.HemisphereLight(0xeaf4ff, 0xd7dce8, 0.75);
scene.add(hemi);

const ground = new THREE.Mesh(
    new THREE.CircleGeometry(4, 80),
    new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.95, metalness: 0.02 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -1;
scene.add(ground);

const root = new THREE.Group();
scene.add(root);

let currentModel = null;
let currentCrownGroup = null;
let currentCrownType = "none";
let currentPatternType = "none";
let originalModelRotation = new THREE.Euler();
let originalModelScale = 1.0;
const crownOffset = new THREE.Vector3(0, 0, 0);
let crownScaleFactor = 1.0;
let crownRotateY = 0;
let crownRotateZ = 0;
const textureLoader = new THREE.TextureLoader();

function resizeRenderer() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
}

function getObjectBounds(object) {
    const box = new THREE.Box3().setFromObject(object);
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    return { box, size, center };
}

function analyzeTopBottomWidth(object) {
    const box = new THREE.Box3().setFromObject(object);
    let sourceMesh = null;
    object.traverse((child) => {
        if (!sourceMesh && child.isMesh) sourceMesh = child;
    });
    if (!sourceMesh) return { topWidth: 0, bottomWidth: 0 };

    const pos = sourceMesh.geometry.attributes.position;
    let topMinX = Infinity, topMaxX = -Infinity, topMinZ = Infinity, topMaxZ = -Infinity;
    let bottomMinX = Infinity, bottomMaxX = -Infinity, bottomMinZ = Infinity, bottomMaxZ = -Infinity;
    let topCount = 0, bottomCount = 0;

    const yMin = box.min.y;
    const yMax = box.max.y;
    const yMid = (yMin + yMax) / 2;

    for (let i = 0; i < pos.count; i++) {
        const v = new THREE.Vector3(pos.getX(i), pos.getY(i), pos.getZ(i));
        sourceMesh.localToWorld(v);
        if (v.y >= yMid) {
            topMinX = Math.min(topMinX, v.x);
            topMaxX = Math.max(topMaxX, v.x);
            topMinZ = Math.min(topMinZ, v.z);
            topMaxZ = Math.max(topMaxZ, v.z);
            topCount++;
        } else {
            bottomMinX = Math.min(bottomMinX, v.x);
            bottomMaxX = Math.max(bottomMaxX, v.x);
            bottomMinZ = Math.min(bottomMinZ, v.z);
            bottomMaxZ = Math.max(bottomMaxZ, v.z);
            bottomCount++;
        }
    }
    const topWidth = topCount > 0 ? (topMaxX - topMinX) + (topMaxZ - topMinZ) : 0;
    const bottomWidth = bottomCount > 0 ? (bottomMaxX - bottomMinX) + (bottomMaxZ - bottomMinZ) : 0;
    return { topWidth, bottomWidth };
}

function tryOrientUpright(object) {
    let info = getObjectBounds(object);
    const sx = info.size.x, sy = info.size.y, sz = info.size.z;
    if (sx > sy * 1.2 && sx > sz) {
        object.rotation.z = -Math.PI / 2;
    } else if (sz > sy * 1.2 && sz > sx) {
        object.rotation.x = Math.PI / 2;
    }
    info = getObjectBounds(object);
    if (info.size.z > info.size.y * 1.15) object.rotation.x += Math.PI / 2;
    const widths = analyzeTopBottomWidth(object);
    if (widths.topWidth > widths.bottomWidth * 1.08) object.rotation.z += Math.PI;
}

function centerAndScaleModel(object) {
    tryOrientUpright(object);
    let box = new THREE.Box3().setFromObject(object);
    let size = new THREE.Vector3();
    let center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    object.position.sub(center);
    const fitScale = 2.2 / Math.max(size.x, size.y, size.z, 0.0001);
    object.scale.setScalar(fitScale);

    box = new THREE.Box3().setFromObject(object);
    size = new THREE.Vector3();
    center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    object.position.sub(center);
    object.position.y += size.y * 0.5;
    controls.target.set(0, size.y * 0.38, 0);
    camera.position.set(0, Math.max(1.2, size.y * 0.95), 3.6);
    controls.update();
}

function applyCylindricalUV(geometry) {
    const pos = geometry.attributes.position;
    if (!pos) return;

    geometry.computeBoundingBox();
    const box = geometry.boundingBox;
    const minY = box.min.y;
    const height = Math.max(box.max.y - box.min.y, 0.0001);
    const count = pos.count;
    const uvs = new Float32Array(count * 2);

    for (let i = 0; i < count; i++) {
        const x = pos.getX(i);
        const y = pos.getY(i);
        const z = pos.getZ(i);
        let u = Math.atan2(z, x) / (Math.PI * 2);
        if (u < 0) u += 1.0;
        const v = 1.0 - (y - minY) / height;
        uvs[i * 2] = u;
        uvs[i * 2 + 1] = v;
    }
    geometry.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
    geometry.attributes.uv.needsUpdate = true;
}

function setModelBaseMaterial() {
    if (!currentModel) return;
    currentModel.traverse((child) => {
        if (!child.isMesh) return;
        if (!child.geometry.attributes.uv) applyCylindricalUV(child.geometry);
        child.material = new THREE.MeshStandardMaterial({
            color: "#d9dde5",
            roughness: 0.90,
            metalness: 0.02,
            side: THREE.DoubleSide
        });
        child.material.needsUpdate = true;
    });
}

function setModelPatternMaterial(patternType) {
    if (!currentModel) return;

    let url = null;
    if (patternType === "huiwen") url = "/patterns/huiwen.png";
    if (patternType === "yunwen") url = "/patterns/yunwen.png";
    if (patternType === "ruyiwen") url = "/patterns/ruyiwen.png";

    if (!url || patternType === "none") {
        setModelBaseMaterial();
        return;
    }

    const tex = textureLoader.load(url);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(1.8, 1.8);

    currentModel.traverse((child) => {
        if (!child.isMesh) return;
        if (!child.geometry.attributes.uv) applyCylindricalUV(child.geometry);
        child.material = new THREE.MeshStandardMaterial({
            color: "#ededed",
            map: tex,
            roughness: 0.88,
            metalness: 0.02,
            side: THREE.DoubleSide
        });
        child.material.needsUpdate = true;
    });
}

function loadPatternTexture(patternType, repeatX = 2, repeatY = 2) {
    let url = null;
    if (patternType === "huiwen") url = "/patterns/huiwen.png";
    if (patternType === "yunwen") url = "/patterns/yunwen.png";
    if (patternType === "ruyiwen") url = "/patterns/ruyiwen.png";
    if (!url) return null;
    const tex = textureLoader.load(url);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(repeatX, repeatY);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

function makeColorMaterial(color, rough = 0.55, metal = 0.08) {
    return new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, side: THREE.DoubleSide });
}

function makePanelMaterial(baseColor, patternType, repeatX = 2, repeatY = 2) {
    const tex = loadPatternTexture(patternType, repeatX, repeatY);
    return new THREE.MeshStandardMaterial({
        color: baseColor,
        map: tex || null,
        roughness: 0.50,
        metalness: 0.08,
        side: THREE.DoubleSide,
        transparent: true
    });
}

function clearCrown() {
    if (!currentCrownGroup) return;
    root.remove(currentCrownGroup);
    currentCrownGroup.traverse((obj) => {
        if (obj.geometry) obj.geometry.dispose?.();
        if (obj.material) obj.material.dispose?.();
    });
    currentCrownGroup = null;
}

function createPearl(radius = 0.02, color = "#ffffff") {
    return new THREE.Mesh(new THREE.SphereGeometry(radius, 16, 16), makeColorMaterial(color, 0.30, 0.18));
}
function createPomPom(radius, color) {
    return new THREE.Mesh(new THREE.SphereGeometry(radius, 18, 18), makeColorMaterial(color, 0.88, 0.02));
}
function createTassel(length = 0.55, color = "#d1d5db", beadColor = "#ef4444") {
    const g = new THREE.Group();
    const bead1 = createPearl(0.028, beadColor);
    g.add(bead1);
    const bead2 = createPearl(0.018, "#f8fafc");
    bead2.position.y = -0.045;
    g.add(bead2);
    const strands = new THREE.Mesh(
        new THREE.CylinderGeometry(0.026, 0.008, length, 18),
        makeColorMaterial(color, 0.95, 0.01)
    );
    strands.position.y = -(length / 2 + 0.08);
    g.add(strands);
    return g;
}
function createCurvedFeather(length = 0.58, color = "#111827", bend = 0.03) {
    const points = [];
    for (let i = 0; i <= 24; i++) {
        const t = i / 24;
        const x = Math.sin(t * Math.PI * 0.55) * bend * t;
        const y = t * length;
        points.push(new THREE.Vector3(x, y, 0));
    }
    const curve = new THREE.CatmullRomCurve3(points);
    const geo = new THREE.TubeGeometry(curve, 40, 0.006, 8, false);
    return new THREE.Mesh(geo, makeColorMaterial(color, 0.78, 0.02));
}
function createBand(radius, tube, material) {
    const geo = new THREE.TorusGeometry(radius, tube, 16, 80, Math.PI);
    const mesh = new THREE.Mesh(geo, material);
    mesh.rotation.z = Math.PI;
    return mesh;
}
function createForeheadPlate(width, height, material) {
    return new THREE.Mesh(new THREE.PlaneGeometry(width, height), material);
}
function createSidePlate(width, height, material) {
    return new THREE.Mesh(new THREE.PlaneGeometry(width, height), material);
}

function positionCrownGroup(group) {
    if (!currentModel) return;
    const { box, size, center } = getObjectBounds(currentModel);
    const headY = box.max.y;
    const crownY = headY - size.y * 0.04;
    const zFront = center.z + size.z * 0.04;
    group.position.set(center.x + crownOffset.x, crownY + crownOffset.y, zFront + crownOffset.z);
    group.rotation.copy(currentModel.rotation);
    group.rotation.y += crownRotateY;
    group.rotation.z += crownRotateZ;
    group.scale.setScalar(originalModelScale * crownScaleFactor);
}

function buildCrown(type) {
    clearCrown();
    if (!currentModel || type === "none") return;

    const { size } = getObjectBounds(currentModel);
    const g = new THREE.Group();
    const black = makeColorMaterial("#111827", 0.75, 0.02);
    const crownW = size.x * 0.45;
    const crownH = size.y * 0.16;

    const band = createBand(crownW * 0.45, size.x * 0.015, black);
    g.add(band);

    const foreheadPlate = createForeheadPlate(crownW * 0.62, crownH * 0.70, makePanelMaterial("#e5e7eb", currentPatternType, 2, 1));
    foreheadPlate.position.set(0, crownH * 0.05, size.z * 0.05);
    g.add(foreheadPlate);

    const centerPlate = createForeheadPlate(crownW * 0.18, crownH * 0.28, makePanelMaterial("#f8fafc", currentPatternType, 1, 1));
    centerPlate.position.set(0, crownH * 0.26, size.z * 0.06);
    g.add(centerPlate);

    const sideL = createSidePlate(crownW * 0.16, crownH * 0.42, makePanelMaterial("#e5e7eb", currentPatternType, 1, 1));
    sideL.position.set(-crownW * 0.36, crownH * 0.02, size.z * 0.04);
    sideL.rotation.z = 0.18;
    g.add(sideL);

    const sideR = createSidePlate(crownW * 0.16, crownH * 0.42, makePanelMaterial("#e5e7eb", currentPatternType, 1, 1));
    sideR.position.set(crownW * 0.36, crownH * 0.02, size.z * 0.04);
    sideR.rotation.z = -0.18;
    g.add(sideR);

    if (type === "qingyi") {
        foreheadPlate.material = makePanelMaterial("#2563eb", currentPatternType, 2, 1);
        centerPlate.material = makePanelMaterial("#1d4ed8", currentPatternType, 1, 1);
        for (let i = -4; i <= 4; i++) {
            const pearl = createPearl(size.x * 0.010, "#ffffff");
            pearl.position.set(i * size.x * 0.035, crownH * 0.20, size.z * 0.06);
            g.add(pearl);
        }
        const tasselL = createTassel(size.y * 0.42, "#d1d5db", "#ef4444");
        tasselL.position.set(-crownW * 0.28, -crownH * 0.08, size.z * 0.05);
        g.add(tasselL);
        const tasselR = createTassel(size.y * 0.42, "#d1d5db", "#ef4444");
        tasselR.position.set(crownW * 0.28, -crownH * 0.08, size.z * 0.05);
        g.add(tasselR);
    }

    if (type === "fenhong") {
        foreheadPlate.material = makePanelMaterial("#fbcfe8", currentPatternType, 2, 1);
        centerPlate.material = makePanelMaterial("#f9a8d4", currentPatternType, 1, 1);
        const centerBall = createPomPom(size.x * 0.035, "#fb7185");
        centerBall.position.set(0, crownH * 0.34, size.z * 0.06);
        g.add(centerBall);
        const tasselL = createTassel(size.y * 0.50, "#f9a8d4", "#fb7185");
        tasselL.position.set(-crownW * 0.24, -crownH * 0.08, size.z * 0.05);
        g.add(tasselL);
        const tasselR = createTassel(size.y * 0.50, "#f9a8d4", "#fb7185");
        tasselR.position.set(crownW * 0.24, -crownH * 0.08, size.z * 0.05);
        g.add(tasselR);
        const featherL = createCurvedFeather(size.y * 0.52, "#f9a8d4", size.x * 0.02);
        featherL.position.set(-crownW * 0.18, crownH * 0.14, 0);
        g.add(featherL);
        const featherR = createCurvedFeather(size.y * 0.52, "#f9a8d4", -size.x * 0.02);
        featherR.position.set(crownW * 0.18, crownH * 0.14, 0);
        g.add(featherR);
    }

    if (type === "heiyi") {
        foreheadPlate.material = makePanelMaterial("#111827", currentPatternType, 2, 1);
        centerPlate.material = makePanelMaterial("#1f2937", currentPatternType, 1, 1);
        const featherL = createCurvedFeather(size.y * 0.58, "#111827", size.x * 0.015);
        featherL.position.set(-crownW * 0.12, crownH * 0.10, 0);
        g.add(featherL);
        const featherR = createCurvedFeather(size.y * 0.58, "#111827", -size.x * 0.015);
        featherR.position.set(crownW * 0.12, crownH * 0.10, 0);
        g.add(featherR);
        const tasselL = createTassel(size.y * 0.56, "#111827", "#111827");
        tasselL.position.set(-crownW * 0.26, -crownH * 0.08, size.z * 0.05);
        g.add(tasselL);
        const tasselR = createTassel(size.y * 0.56, "#111827", "#111827");
        tasselR.position.set(crownW * 0.26, -crownH * 0.08, size.z * 0.05);
        g.add(tasselR);
    }

    if (type === "zizhu") {
        foreheadPlate.material = makePanelMaterial("#312e81", currentPatternType, 2, 1);
        centerPlate.material = makePanelMaterial("#4338ca", currentPatternType, 1, 1);
        const mainBall = createPomPom(size.x * 0.040, "#8b5cf6");
        mainBall.position.set(0, crownH * 0.34, size.z * 0.06);
        g.add(mainBall);
        const tasselL = createTassel(size.y * 0.42, "#d1d5db", "#8b5cf6");
        tasselL.position.set(-crownW * 0.24, -crownH * 0.08, size.z * 0.05);
        g.add(tasselL);
        const tasselR = createTassel(size.y * 0.42, "#d1d5db", "#8b5cf6");
        tasselR.position.set(crownW * 0.24, -crownH * 0.08, size.z * 0.05);
        g.add(tasselR);
    }

    positionCrownGroup(g);
    currentCrownGroup = g;
    root.add(g);
}

window.applyCrown = function(type) {
    currentCrownType = type;
    crownOffset.set(0, 0, 0);
    crownScaleFactor = 1.0;
    crownRotateY = 0;
    crownRotateZ = 0;
    buildCrown(type);
};

window.applyPattern = function(type) {
    currentPatternType = type;
    setModelPatternMaterial(type);
};

window.moveCrown = function(dx, dy, dz) {
    if (!currentCrownGroup) return;
    crownOffset.x += dx;
    crownOffset.y += dy;
    crownOffset.z += dz;
    positionCrownGroup(currentCrownGroup);
};
window.scaleCrown = function(factor) {
    if (!currentCrownGroup) return;
    crownScaleFactor *= factor;
    crownScaleFactor = Math.max(0.5, Math.min(2.5, crownScaleFactor));
    positionCrownGroup(currentCrownGroup);
};
window.rotateCrownY = function(delta) {
    if (!currentCrownGroup) return;
    crownRotateY += delta;
    positionCrownGroup(currentCrownGroup);
};
window.rotateCrownZ = function(delta) {
    if (!currentCrownGroup) return;
    crownRotateZ += delta;
    positionCrownGroup(currentCrownGroup);
};
window.resetCrownAdjust = function() {
    if (!currentCrownGroup) return;
    crownOffset.set(0, 0, 0);
    crownScaleFactor = 1.0;
    crownRotateY = 0;
    crownRotateZ = 0;
    positionCrownGroup(currentCrownGroup);
};
window.rotateModelY = function(delta) {
    if (!currentModel) return;
    currentModel.rotation.y += delta;
    if (currentCrownType !== "none") buildCrown(currentCrownType);
};
window.rotateModelZ = function(delta) {
    if (!currentModel) return;
    currentModel.rotation.z += delta;
    if (currentCrownType !== "none") buildCrown(currentCrownType);
};
window.rotateModelX = function(delta) {
    if (!currentModel) return;
    currentModel.rotation.x += delta;
    if (currentCrownType !== "none") buildCrown(currentCrownType);
};
window.resetModelRotation = function() {
    if (!currentModel) return;
    currentModel.rotation.copy(originalModelRotation);
    if (currentCrownType !== "none") buildCrown(currentCrownType);
};

const modelUrl = {{ model_url|tojson }};
if (modelUrl) {
    const loader = new OBJLoader();
    loader.load(
        modelUrl,
        (object) => {
            currentModel = object;
            centerAndScaleModel(object);
            originalModelRotation.copy(object.rotation);
            originalModelScale = object.scale.x;
            root.add(object);
            setModelBaseMaterial();
        },
        undefined,
        (err) => { console.error("OBJ 加载失败：", err); }
    );
}

/* 动作预览小窗 */
const actionContainer = document.getElementById("actionViewer");
const actionRenderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
actionRenderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
actionContainer.appendChild(actionRenderer.domElement);

const actionScene = new THREE.Scene();
actionScene.background = new THREE.Color(0xf8fbff);
const actionCamera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
actionCamera.position.set(0, 0.8, 5.2);
actionCamera.lookAt(0, 0.15, 0);
actionScene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.2));
const actionDir = new THREE.DirectionalLight(0xffffff, 1.0);
actionDir.position.set(3,4,2);
actionScene.add(actionDir);
const actionRoot = new THREE.Group();
actionScene.add(actionRoot);
const actionGround = new THREE.Mesh(
    new THREE.CircleGeometry(2.5, 40),
    new THREE.MeshStandardMaterial({ color: 0xe8eef7, roughness: 0.95, metalness: 0.02 })
);
actionGround.rotation.x = -Math.PI / 2;
actionGround.position.y = -1.0;
actionScene.add(actionGround);

function rigMat(color) { return new THREE.MeshStandardMaterial({ color, roughness: 0.85, metalness: 0.03 }); }
const rigTorso = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.4, 0.45), rigMat(0x6b7280));
rigTorso.position.y = 0;
actionRoot.add(rigTorso);
const rigNeckPivot = new THREE.Group();
rigNeckPivot.position.set(0, 0.95, 0);
actionRoot.add(rigNeckPivot);
const rigHead = new THREE.Mesh(new THREE.SphereGeometry(0.33, 24, 24), rigMat(0x4b5563));
rigHead.position.y = 0.35;
rigNeckPivot.add(rigHead);
const rigLS = new THREE.Group(); rigLS.position.set(-0.52, 0.45, 0); actionRoot.add(rigLS);
const rigLUA = new THREE.Mesh(new THREE.BoxGeometry(0.26,0.72,0.26), rigMat(0x9ca3af)); rigLUA.position.y = -0.36; rigLS.add(rigLUA);
const rigLE = new THREE.Group(); rigLE.position.set(0,-0.72,0); rigLS.add(rigLE);
const rigLFA = new THREE.Mesh(new THREE.BoxGeometry(0.22,0.64,0.22), rigMat(0xcbd5e1)); rigLFA.position.y = -0.32; rigLE.add(rigLFA);
const rigRS = new THREE.Group(); rigRS.position.set(0.52, 0.45, 0); actionRoot.add(rigRS);
const rigRUA = new THREE.Mesh(new THREE.BoxGeometry(0.26,0.72,0.26), rigMat(0x9ca3af)); rigRUA.position.y = -0.36; rigRS.add(rigRUA);
const rigRE = new THREE.Group(); rigRE.position.set(0,-0.72,0); rigRS.add(rigRE);
const rigRFA = new THREE.Mesh(new THREE.BoxGeometry(0.22,0.64,0.22), rigMat(0xcbd5e1)); rigRFA.position.y = -0.32; rigRE.add(rigRFA);
actionRoot.position.y = -0.18;
let actionMode = "idle";
let actionTime = 0;
window.playNod = function() { actionMode = "nod"; actionTime = 0; };
window.playElbow = function() { actionMode = "elbow"; actionTime = 0; };
window.playLoop = function() { actionMode = "loop"; actionTime = 0; };
window.stopMiniAnim = function() {
    actionMode = "idle";
    actionTime = 0;
    rigNeckPivot.rotation.x = 0;
    rigLE.rotation.z = 0;
    rigRE.rotation.z = 0;
};
function updateAction(dt) {
    actionTime += dt;
    if (actionMode === "idle") return;
    if (actionMode === "nod") {
        rigNeckPivot.rotation.x = Math.sin(actionTime * 4.5) * 0.35;
        rigLE.rotation.z = 0; rigRE.rotation.z = 0;
        if (actionTime > 1.8) { actionMode = "idle"; rigNeckPivot.rotation.x = 0; }
        return;
    }
    if (actionMode === "elbow") {
        rigNeckPivot.rotation.x = 0;
        rigLE.rotation.z = -Math.abs(Math.sin(actionTime * 3.2)) * 1.05;
        rigRE.rotation.z = Math.abs(Math.sin(actionTime * 3.2)) * 1.05;
        if (actionTime > 2.1) { actionMode = "idle"; rigLE.rotation.z = 0; rigRE.rotation.z = 0; }
        return;
    }
    if (actionMode === "loop") {
        rigNeckPivot.rotation.x = Math.sin(actionTime * 3.0) * 0.22;
        rigLE.rotation.z = -Math.abs(Math.sin(actionTime * 2.2)) * 0.95;
        rigRE.rotation.z = Math.abs(Math.sin(actionTime * 2.2)) * 0.95;
    }
}
function resizeActionRenderer() {
    const w = actionContainer.clientWidth, h = actionContainer.clientHeight;
    actionRenderer.setSize(w, h, false);
    actionCamera.aspect = w / h;
    actionCamera.updateProjectionMatrix();
}

let lastTime = performance.now();
function animate(now) {
    const dt = Math.min((now - lastTime) / 1000, 0.05);
    lastTime = now;
    resizeRenderer();
    controls.update();
    renderer.render(scene, camera);

    resizeActionRenderer();
    updateAction(dt);
    actionRoot.rotation.y += 0.0035;
    actionRenderer.render(actionScene, actionCamera);

    requestAnimationFrame(animate);
}
animate(performance.now());
</script>
</body>
</html>
'''


def run_triposr(image_path, out_dir):
    cmd = ["python", "run.py", image_path, "--output-dir", out_dir]
    result = subprocess.run(
        cmd,
        cwd=TRIPOSR_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore"
    )
    return result


def find_generated_obj(out_dir):
    for root, _, files in os.walk(out_dir):
        for name in files:
            if name.lower().endswith('.obj'):
                return os.path.join(root, name)
    return None


@app.route('/')
def home():
    return render_template_string(
        HTML,
        preview_image=None,
        cutout_image=None,
        model_url=None,
        status="等待上传图片并生成 3D 模型。",
        error=None,
        success=None,
        export_url=None,
    )


@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('image')
    if not file or file.filename == '':
        return render_template_string(
            HTML,
            preview_image=None,
            cutout_image=None,
            model_url=None,
            status=None,
            error='你还没有选择图片。',
            success=None,
            export_url=None,
        )

    batch_name = datetime.now().strftime('%Y%m%d_%H%M%S')
    batch_folder = os.path.join(UPLOAD_FOLDER, batch_name)
    gen_folder = os.path.join(GENERATED_FOLDER, batch_name)
    os.makedirs(batch_folder, exist_ok=True)
    os.makedirs(gen_folder, exist_ok=True)

    safe_name = secure_filename(file.filename) or 'input.png'
    save_path = os.path.join(batch_folder, safe_name)
    file.save(save_path)

    cutout_name = os.path.splitext(safe_name)[0] + '_cutout.png'
    cutout_path = os.path.join(batch_folder, cutout_name)
    cutout_ok, cutout_err = make_cutout(save_path, cutout_path)

    input_for_3d = cutout_path if cutout_ok else save_path
    result = run_triposr(input_for_3d, gen_folder)

    if result.returncode != 0:
        return render_template_string(
            HTML,
            preview_image=f'/uploads/{batch_name}/{safe_name}',
            cutout_image=f'/uploads/{batch_name}/{cutout_name}' if cutout_ok else None,
            model_url=None,
            status='模型生成失败。',
            error='TripoSR 生成失败，请重新尝试。',
            success=None,
            export_url=None,
        )

    obj_path = find_generated_obj(gen_folder)
    if not obj_path:
        return render_template_string(
            HTML,
            preview_image=f'/uploads/{batch_name}/{safe_name}',
            cutout_image=f'/uploads/{batch_name}/{cutout_name}' if cutout_ok else None,
            model_url=None,
            status='模型生成完成。',
            error='模型生成完成，但没有找到 OBJ 文件。',
            success=None,
            export_url=None,
        )

    rel_obj = os.path.relpath(obj_path, GENERATED_FOLDER).replace('\\', '/')

    success_msg = '3D 模型生成成功，右侧已加载真实 OBJ 模型。'
    success_msg += '\n模型默认改成淡灰色。'
    success_msg += '\n纹样直接贴在模型表面。'
    success_msg += '\n人物微调窗口已放到右上。'
    success_msg += '\n动作预览窗口和关节拆分参考图都固定在右侧。'
    if cutout_ok:
        success_msg += '\n主体抠图结果已显示在左侧。'
    elif cutout_err:
        success_msg += f'\n主体抠图失败：{cutout_err}'

    return render_template_string(
        HTML,
        preview_image=f'/uploads/{batch_name}/{safe_name}',
        cutout_image=f'/uploads/{batch_name}/{cutout_name}' if cutout_ok else None,
        model_url=f'/generated/{rel_obj}',
        status='模型生成完成。',
        error=None,
        success=success_msg,
        export_url=f'/generated/{rel_obj}',
    )


@app.route('/uploads/<batch>/<filename>')
def uploaded_file(batch, filename):
    return send_from_directory(os.path.join(UPLOAD_FOLDER, batch), filename)


@app.route('/generated/<path:filename>')
def generated_file(filename):
    return send_from_directory(GENERATED_FOLDER, filename)


@app.route('/patterns/<filename>')
def pattern_file(filename):
    return send_from_directory(PATTERN_FOLDER, filename)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
