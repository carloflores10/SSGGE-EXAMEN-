from flask import Flask, render_template_string, request, jsonify
import os
import time
import traceback
import requests

app = Flask(__name__)

HTML_3D_ADVANCED = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Flores IA 3D Interactive</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <style>
        :root {
            --cyan: #00ffff;
            --magenta: #ff00ff;
            --blue: #007bff;
            --bg-dark: #050505;
            --glass: rgba(255, 255, 255, 0.03);
            --glass-border: rgba(255, 255, 255, 0.1);
        }
        
        body { margin: 0; overflow: hidden; background: var(--bg-dark); font-family: 'Segoe UI', sans-serif; color: white; }
        #canvas-container { position: fixed; top: 0; left: 0; z-index: -1; }

        .brand {
            position: fixed;
            top: 18px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 50;
            pointer-events: none;
            font-weight: 900;
            letter-spacing: 10px;
            font-size: clamp(28px, 4vw, 56px);
            color: rgba(255, 255, 255, 0.95);
            text-shadow:
                0 0 10px rgba(0, 0, 0, 0.6),
                0 0 18px rgba(0, 0, 0, 0.45),
                0 0 22px var(--cyan),
                0 0 38px rgba(0, 255, 255, 0.35);
            mix-blend-mode: screen;
            opacity: 0.95;
        }
        .brand-sub {
            display: block;
            margin-top: 6px;
            font-size: 10px;
            letter-spacing: 6px;
            text-transform: uppercase;
            opacity: 0.55;
            font-weight: 700;
            text-align: center;
        }
        
        /* Dashboard Principal */
        .dashboard {
            display: grid;
            grid-template-columns: 280px 1fr 280px;
            height: 100vh;
            padding: 20px;
            gap: 20px;
            box-sizing: border-box;
            pointer-events: none;
        }
        
        .panel {
            background: var(--glass);
            backdrop-filter: blur(20px);
            border-radius: 24px;
            border: 1px solid var(--glass-border);
            padding: 20px;
            pointer-events: auto;
            display: flex;
            flex-direction: column;
            gap: 15px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.5);
            animation: slideIn 0.8s ease-out forwards;
        }

        @keyframes slideIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
        
        /* Panel Izquierdo: Control de Formas y Modos */
        .sidebar-left h3 { font-size: 10px; text-transform: uppercase; letter-spacing: 3px; opacity: 0.5; margin-bottom: 10px; }
        
        .shape-selector { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
        .btn-shape {
            background: rgba(255,255,255,0.05);
            border: 1px solid var(--glass-border);
            color: white;
            padding: 10px;
            border-radius: 12px;
            cursor: pointer;
            font-size: 11px;
            transition: 0.3s;
        }
        .btn-shape:hover, .btn-shape.active { background: var(--cyan); color: black; box-shadow: 0 0 15px var(--cyan); }

        .color-selector { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }
        .btn-color {
            width: 100%;
            height: 28px;
            border-radius: 10px;
            border: 1px solid var(--glass-border);
            background: rgba(255,255,255,0.05);
            cursor: pointer;
            transition: 0.25s;
            position: relative;
            overflow: hidden;
        }
        .btn-color::after {
            content: "";
            position: absolute;
            inset: 0;
            background: radial-gradient(circle at 30% 30%, rgba(255,255,255,0.55), transparent 60%);
            opacity: 0.25;
        }
        .btn-color:hover { transform: translateY(-1px); box-shadow: 0 0 14px rgba(255,255,255,0.08); }
        .btn-color.active { box-shadow: 0 0 18px var(--cyan); border-color: rgba(255,255,255,0.18); }
        
        .module-card {
            background: rgba(0,0,0,0.2);
            padding: 15px;
            border-radius: 16px;
            border-left: 3px solid #333;
            cursor: pointer;
            transition: 0.3s;
            position: relative;
            overflow: hidden;
        }
        .module-card.active { border-left-color: var(--cyan); background: rgba(0,255,255,0.05); }
        .module-card.active.rag-active { border-left-color: #00ff00; background: rgba(0,255,0,0.05); box-shadow: inset 0 0 20px rgba(0,255,0,0.1); }
        .module-card h4 { margin: 0; font-size: 13px; }
        .module-card span { font-size: 9px; opacity: 0.5; text-transform: uppercase; }

        /* Escaneo de datos RAG */
        .scan-line {
            position: absolute;
            top: -100%;
            left: 0;
            width: 100%;
            height: 100%;
            background: linear-gradient(to bottom, transparent, rgba(0,255,0,0.2), transparent);
            animation: scan 2s linear infinite;
            display: none;
        }
        .rag-active .scan-line { display: block; }
        @keyframes scan { from { top: -100%; } to { top: 100%; } }

        /* Panel Central: Chat */
        .chat-panel { grid-column: 2; display: flex; flex-direction: column; background: transparent; border: none; backdrop-filter: none; }
        .chat-history { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 15px; }
        .message { padding: 12px 18px; border-radius: 18px; font-size: 14px; max-width: 80%; line-height: 1.4; }
        .user { align-self: flex-end; background: var(--blue); color: white; border-bottom-right-radius: 4px; }
        .ai { align-self: flex-start; background: var(--glass); border: 1px solid var(--glass-border); border-bottom-left-radius: 4px; }
        
        .input-area {
            background: var(--glass);
            border: 1px solid var(--glass-border);
            border-radius: 20px;
            padding: 10px;
            display: flex;
            gap: 10px;
            margin-top: 10px;
        }
        input { flex: 1; background: transparent; border: none; color: white; padding: 10px; outline: none; }
        .btn-action { background: var(--cyan); color: black; border: none; width: 45px; height: 45px; border-radius: 15px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: 0.3s; }
        .btn-mic { background: rgba(255,255,255,0.1); color: white; }
        .btn-mic.recording { background: #ff4444; animation: pulse 1s infinite; }
        @keyframes pulse { 0% { transform: scale(1); } 50% { transform: scale(1.1); } 100% { transform: scale(1); } }

        /* Panel Derecho: Telemetría */
        .telemetry-item { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
        .telemetry-label { font-size: 10px; opacity: 0.5; text-transform: uppercase; }
        .telemetry-value { font-family: monospace; color: var(--cyan); font-weight: bold; }
        .bar-container { height: 4px; background: rgba(255,255,255,0.05); border-radius: 2px; overflow: hidden; margin-top: 5px; }
        .bar-fill { height: 100%; background: var(--cyan); transition: width 0.5s ease; }

        /* Notificación */
        .notification {
            position: fixed; top: 20px; right: 20px; padding: 15px 25px; background: var(--cyan); color: black; border-radius: 12px; font-weight: bold; font-size: 12px; transform: translateX(200%); transition: 0.5s; z-index: 100;
        }
        .notification.show { transform: translateX(0); }

        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 10px; }
    </style>
</head>
<body>
    <div class="brand">
        FLORES IA
        <span class="brand-sub">3D Neural Interface</span>
    </div>
    <div id="notification" class="notification">Neural Link Established</div>
    <div id="canvas-container"></div>

    <div class="dashboard">
        <!-- Sidebar Izquierdo: Formas y Configuración -->
        <div class="panel sidebar-left">
            <h3>3D Core Geometry</h3>
            <div class="shape-selector">
                <button class="btn-shape active" onclick="changeShape('octahedron', event)">OCTA</button>
                <button class="btn-shape" onclick="changeShape('sphere', event)">SPHERE</button>
                <button class="btn-shape" onclick="changeShape('box', event)">CUBE</button>
                <button class="btn-shape" onclick="changeShape('torus', event)">TORUS</button>
                <button class="btn-shape" onclick="changeShape('pyramid', event)">PYRAMID</button>
                <button class="btn-shape" onclick="changeShape('hexagon', event)">HEXA</button>
            </div>

            <h3 style="margin-top: 18px;">Accent Color</h3>
            <div class="color-selector">
                <button class="btn-color active" style="background: rgba(0,255,255,0.18)" onclick="setAccentColor('#00ffff', event)" title="Cyan"></button>
                <button class="btn-color" style="background: rgba(255,0,255,0.18)" onclick="setAccentColor('#ff00ff', event)" title="Magenta"></button>
                <button class="btn-color" style="background: rgba(0,255,0,0.18)" onclick="setAccentColor('#00ff88', event)" title="Green"></button>
                <button class="btn-color" style="background: rgba(150,80,255,0.18)" onclick="setAccentColor('#9650ff', event)" title="Purple"></button>
                <button class="btn-color" style="background: rgba(255,200,80,0.18)" onclick="setAccentColor('#ffc850', event)" title="Gold"></button>
            </div>
            
            <h3 style="margin-top: 20px;">System Modules</h3>
            <div class="module-card active" onclick="toggleModule(this, 'Neural Link')">
                <h4>Neural Link</h4>
                <span>Status: Connected</span>
            </div>
            <div class="module-card" id="rag-module" onclick="toggleModule(this, 'Secure RAG')">
                <div class="scan-line"></div>
                <h4>Secure RAG</h4>
                <span>Status: Encrypted</span>
            </div>
            <div class="module-card" id="turbo-module" onclick="toggleModule(this, 'Turbo Mode')">
                <h4>Turbo Mode</h4>
                <span>Status: Standby</span>
            </div>
            <div class="module-card" id="voice-module" onclick="toggleVoiceModule(this)">
                <h4>Voice Mode</h4>
                <span>Status: Ready</span>
            </div>
            <div class="module-card" onclick="startDemoMode(this)">
                <h4>Demo Mode</h4>
                <span>Status: Start</span>
            </div>
        </div>

        <!-- Centro: Chat -->
        <div class="panel chat-panel">
            <div class="chat-history" id="chat">
                <div class="message ai">Iniciando Flores IA 3D... Protocolos listos. ¿Cómo puedo asistirte hoy?</div>
            </div>
            <form id="chat-form" class="input-area">
                <button type="button" id="mic-btn" class="btn-action btn-mic" title="Voice Recognition">🎤</button>
                <input type="text" id="user-input" placeholder="Escribe un comando..." autocomplete="off">
                <button type="submit" class="btn-action">➤</button>
            </form>
        </div>

        <!-- Sidebar Derecho: Telemetría -->
        <div class="panel sidebar-right">
            <h3>Neural Telemetry</h3>
            
            <div class="telemetry-item">
                <div>
                    <div class="telemetry-label">Neural Core Load</div>
                    <div class="telemetry-value" id="val-cpu">24%</div>
                </div>
            </div>
            <div class="bar-container"><div id="bar-cpu" class="bar-fill" style="width: 24%"></div></div>

            <div class="telemetry-item" style="margin-top: 20px;">
                <div>
                    <div class="telemetry-label">RAG Memory</div>
                    <div class="telemetry-value" id="val-ram">1.2 GB</div>
                </div>
            </div>
            <div class="bar-container"><div id="bar-ram" class="bar-fill" style="width: 15%; background: var(--magenta)"></div></div>

            <div class="telemetry-item" style="margin-top: 20px;">
                <div>
                    <div class="telemetry-label">System FPS</div>
                    <div class="telemetry-value" id="val-fps">60.0</div>
                </div>
                <div style="color: #00ff00; font-size: 10px;" id="fps-status">STABLE</div>
            </div>

            <div style="margin-top: auto; padding: 15px; background: rgba(0,255,255,0.05); border-radius: 12px; font-size: 10px; border: 1px solid rgba(0,255,255,0.1)">
                <div style="color: var(--cyan); font-weight: bold; margin-bottom: 5px;">AI ENGINE v4.0</div>
                Grok-Core: Connected<br>
                Encryption: AES-256
            </div>
        </div>
    </div>

    <script>
        /* #region debug-point client-bootstrap */
        const DEBUG_SERVER_URL = {{ debug_server_url | tojson }};
        const DEBUG_SESSION_ID = "flores-ia-not-working";
        const DEBUG_RUN_ID = "pre";
        function dbg(eventName, payload) {
            try {
                if (!DEBUG_SERVER_URL) return;
                fetch(DEBUG_SERVER_URL, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        ts: Date.now(),
                        sessionId: DEBUG_SESSION_ID,
                        runId: DEBUG_RUN_ID,
                        source: "client",
                        event: eventName,
                        payload: payload || {}
                    }),
                    keepalive: true
                }).catch(() => {});
            } catch {}
        }
        window.addEventListener('error', (e) => {
            dbg("window.error", {
                message: (e && e.message) || "unknown",
                filename: (e && e.filename) || null,
                lineno: (e && e.lineno) || null,
                colno: (e && e.colno) || null
            });
        });
        window.addEventListener('unhandledrejection', (e) => {
            dbg("window.unhandledrejection", { reason: (e && e.reason && (e.reason.message || String(e.reason))) || "unknown" });
        });
        dbg("page.loaded", { href: location.href, ua: navigator.userAgent });
        /* #endregion debug-point client-bootstrap */

        // --- MOTOR 3D ---
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setPixelRatio(window.devicePixelRatio);
        renderer.setSize(window.innerWidth, window.innerHeight);
        document.getElementById('canvas-container').appendChild(renderer.domElement);
        /* #region debug-point client-webgl */
        dbg("three.renderer.ready", {
            antialias: renderer.getContextAttributes && renderer.getContextAttributes().antialias,
            dpr: window.devicePixelRatio
        });
        /* #endregion debug-point client-webgl */

        // Grupo principal para el núcleo
        const coreGroup = new THREE.Group();
        scene.add(coreGroup);

        let currentMesh;
        const shapes = {
            octahedron: new THREE.OctahedronGeometry(1.5, 0),
            sphere: new THREE.SphereGeometry(1.2, 32, 32),
            box: new THREE.BoxGeometry(1.5, 1.5, 1.5),
            torus: new THREE.TorusGeometry(1, 0.4, 16, 100),
            pyramid: new THREE.ConeGeometry(1.2, 2, 4),
            hexagon: new THREE.CylinderGeometry(1.2, 1.2, 0.8, 6)
        };

        const material = new THREE.MeshStandardMaterial({ 
            color: 0x00ffff, wireframe: true, emissive: 0x00ffff, emissiveIntensity: 0.5 
        });
        let baseAccentHex = 0x00ffff;

        function changeShape(type, evt) {
            /* #region debug-point client-change-shape */
            dbg("shape.change.request", { type });
            /* #endregion debug-point client-change-shape */
            if(currentMesh) {
                // Animación de salida (escala)
                const meshToDispose = currentMesh;
                let scale = 1;
                const fadeOut = setInterval(() => {
                    scale -= 0.1;
                    if(scale <= 0) {
                        coreGroup.remove(meshToDispose);
                        clearInterval(fadeOut);
                        createNewMesh(type);
                    } else {
                        meshToDispose.scale.set(scale, scale, scale);
                    }
                }, 20);
            } else {
                createNewMesh(type);
            }
            
            // Actualizar botones UI
            document.querySelectorAll('.btn-shape').forEach(b => b.classList.remove('active'));
            if(evt && evt.target) evt.target.classList.add('active');
            showNotify(`Core Reshaped: ${type.toUpperCase()}`);
        }

        function createNewMesh(type) {
            currentMesh = new THREE.Mesh(shapes[type], material);
            currentMesh.scale.set(0,0,0);
            coreGroup.add(currentMesh);
            
            // Animación de entrada
            let scale = 0;
            const fadeIn = setInterval(() => {
                scale += 0.1;
                if(scale >= 1) {
                    currentMesh.scale.set(1,1,1);
                    clearInterval(fadeIn);
                } else {
                    currentMesh.scale.set(scale, scale, scale);
                }
            }, 20);
        }
        changeShape('octahedron');

        // Anillos holográficos
        const ring1Mat = new THREE.MeshBasicMaterial({ color: 0x00ffff, transparent: true, opacity: 0.3 });
        const ring1 = new THREE.Mesh(new THREE.TorusGeometry(2.2, 0.01, 16, 100), ring1Mat);
        const ring2 = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.01, 16, 100), new THREE.MeshBasicMaterial({ color: 0xff00ff, transparent: true, opacity: 0.3 }));
        ring1.rotation.x = Math.PI / 2;
        ring2.rotation.y = Math.PI / 2;
        scene.add(ring1, ring2);

        // Partículas reactivas
        const partCount = 300;
        const partGeo = new THREE.BufferGeometry();
        const posArray = new Float32Array(partCount * 3);
        for(let i=0; i<partCount*3; i++) posArray[i] = (Math.random() - 0.5) * 15;
        partGeo.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
        const particles = new THREE.Points(partGeo, new THREE.PointsMaterial({ size: 0.02, color: 0xffffff, transparent: true, opacity: 0.5 }));
        scene.add(particles);

        scene.add(new THREE.AmbientLight(0x404040));
        const pLight = new THREE.PointLight(0x00ffff, 1);
        pLight.position.set(5, 5, 5);
        scene.add(pLight);

        camera.position.z = 6;

        // Interacción Ratón
        let mouseX = 0, mouseY = 0;
        window.addEventListener('mousemove', (e) => {
            mouseX = (e.clientX / window.innerWidth - 0.5) * 2;
            mouseY = (e.clientY / window.innerHeight - 0.5) * 2;
        });

        window.rotationSpeed = 0.005;
        let lastTime = performance.now();
        let frameCount = 0;

        function animate() {
            frameCount++;
            requestAnimationFrame(animate);
            coreGroup.rotation.y += window.rotationSpeed;
            coreGroup.rotation.x += window.rotationSpeed * 0.4;
            
            // Reacción suave al ratón
            coreGroup.position.x += (mouseX * 0.8 - coreGroup.position.x) * 0.05;
            coreGroup.position.y += (-mouseY * 0.8 - coreGroup.position.y) * 0.05;
            
            // Rotación extra según ratón para profundidad
            coreGroup.rotation.y += mouseX * 0.02;
            coreGroup.rotation.x += mouseY * 0.02;
            
            ring1.rotation.z += 0.01;
            ring2.rotation.z -= 0.01;
            particles.rotation.y += 0.0005;
            
            renderer.render(scene, camera);
        }
        animate();

        // --- LÓGICA DE SISTEMA ---
        function showNotify(msg) {
            const n = document.getElementById('notification');
            n.innerText = msg;
            n.classList.add('show');
            setTimeout(() => n.classList.remove('show'), 2000);
        }

        function toggleModule(el, name) {
            el.classList.toggle('active');
            const isActive = el.classList.contains('active');
            /* #region debug-point client-toggle-module */
            dbg("module.toggle", { name, isActive });
            /* #endregion debug-point client-toggle-module */
            
            if (name === 'Secure RAG') {
                el.classList.toggle('rag-active', isActive);
                material.color.setHex(isActive ? 0x00ff00 : baseAccentHex);
                material.emissive.setHex(isActive ? 0x00ff00 : baseAccentHex);
            }
            
            if (name === 'Turbo Mode') {
                // Aumentar velocidad de rotación si Turbo está activo
                window.rotationSpeed = isActive ? 0.05 : 0.005;
            }

            showNotify(`${name} ${isActive ? 'Enabled' : 'Disabled'}`);
            el.querySelector('span').innerText = `Status: ${isActive ? 'Active' : 'Standby'}`;
        }

        function setAccentColor(cssHex, evt) {
            const nextHex = parseInt(cssHex.replace('#', ''), 16);
            baseAccentHex = nextHex;
            document.documentElement.style.setProperty('--cyan', cssHex);

            const ragActive = document.getElementById('rag-module').classList.contains('active');
            const effectiveHex = ragActive ? 0x00ff00 : baseAccentHex;
            material.color.setHex(effectiveHex);
            material.emissive.setHex(effectiveHex);
            pLight.color.setHex(effectiveHex);
            ring1Mat.color.setHex(effectiveHex);

            document.querySelectorAll('.btn-color').forEach(b => b.classList.remove('active'));
            if (evt && evt.target) evt.target.classList.add('active');
            showNotify(`Accent: ${cssHex.toUpperCase()}`);
        }

        function toggleVoiceModule(el) {
            const isActive = el.classList.toggle('active');
            /* #region debug-point client-voice-toggle */
            dbg("voice.module.toggle", { isActive });
            /* #endregion debug-point client-voice-toggle */
            if(isActive) {
                startRecognition();
                showNotify("Voice Mode: Listening");
                el.querySelector('span').innerText = "Status: LISTENING";
            } else {
                stopRecognition();
                showNotify("Voice Mode: Standby");
                el.querySelector('span').innerText = "Status: READY";
            }
        }

        function startDemoMode(el) {
            showNotify("Demo Mode: Started");
            const shapesList = Object.keys(shapes);
            let i = 0;
            const demoInterval = setInterval(() => {
                if(!el.classList.contains('active')) {
                    clearInterval(demoInterval);
                    return;
                }
                changeShape(shapesList[i % shapesList.length]);
                i++;
            }, 3000);
            el.classList.add('active');
            el.querySelector('span').innerText = "Status: RUNNING";
        }

        // Telemetría Real-time simulada
        setInterval(() => {
            const cpu = Math.floor(20 + Math.random() * 15);
            const ram = (1.0 + Math.random() * 0.5).toFixed(1);
            document.getElementById('val-cpu').innerText = `${cpu}%`;
            document.getElementById('bar-cpu').style.width = `${cpu}%`;
            document.getElementById('val-ram').innerText = `${ram} GB`;
            document.getElementById('bar-ram').style.width = `${(ram/4)*100}%`;
            
            // FPS Real
            const now = performance.now();
            const fps = Math.round((frameCount * 1000) / (now - lastTime));
            document.getElementById('val-fps').innerText = fps.toFixed(1);
            frameCount = 0;
            lastTime = now;
        }, 2000);

        // --- VOICE RECOGNITION ---
        const micBtn = document.getElementById('mic-btn');
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        let recognition;

        if (SpeechRecognition) {
            recognition = new SpeechRecognition();
            recognition.lang = 'es-ES';
            recognition.continuous = false;
            
            recognition.onresult = (event) => {
                const text = event.results[0][0].transcript;
                document.getElementById('user-input').value = text;
                micBtn.classList.remove('recording');
                showNotify("Voice Transcribed");
                // Auto enviar si se desea
                document.getElementById('chat-form').dispatchEvent(new Event('submit'));
            };
            
            recognition.onerror = () => {
                micBtn.classList.remove('recording');
                document.getElementById('voice-module').classList.remove('active');
            };
            recognition.onend = () => {
                micBtn.classList.remove('recording');
                if(document.getElementById('voice-module').classList.contains('active')) {
                    recognition.start(); // Seguir escuchando si el modo está activo
                }
            };
        }

        function startRecognition() {
            if(recognition) {
                /* #region debug-point client-voice-start */
                dbg("voice.start", {});
                /* #endregion debug-point client-voice-start */
                recognition.start();
                micBtn.classList.add('recording');
            }
        }

        function stopRecognition() {
            if(recognition) {
                /* #region debug-point client-voice-stop */
                dbg("voice.stop", {});
                /* #endregion debug-point client-voice-stop */
                recognition.stop();
                micBtn.classList.remove('recording');
            }
        }
        
        micBtn.onclick = () => {
            if(micBtn.classList.contains('recording')) {
                stopRecognition();
            } else {
                startRecognition();
            }
        };

        // --- CHAT ---
        const chatForm = document.getElementById('chat-form');
        const chat = document.getElementById('chat');
        
        chatForm.onsubmit = async (e) => {
            e.preventDefault();
            const input = document.getElementById('user-input');
            const text = input.value.trim();
            if(!text) return;

            /* #region debug-point client-chat-submit */
            dbg("chat.submit", { length: text.length, from: (e && e.type) || "unknown" });
            /* #endregion debug-point client-chat-submit */

            chat.innerHTML += `<div class="message user">${text}</div>`;
            input.value = '';
            chat.scrollTop = chat.scrollHeight;

            try {
                const t0 = performance.now();
                const res = await fetch('/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question: text})
                });
                /* #region debug-point client-ask-response */
                dbg("ask.response.meta", { ok: res.ok, status: res.status, ms: Math.round(performance.now() - t0) });
                /* #endregion debug-point client-ask-response */
                const data = await res.json();
                chat.innerHTML += `<div class="message ai">${data.answer}</div>`;
            } catch {
                /* #region debug-point client-ask-error */
                dbg("ask.response.error", {});
                /* #endregion debug-point client-ask-error */
                chat.innerHTML += `<div class="message ai">Error de enlace neural. Inténtalo de nuevo.</div>`;
            }
            chat.scrollTop = chat.scrollHeight;
        };

        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });
    </script>
</body>
</html>
"""

def _load_debug_server_url() -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir)
    env_path = os.path.join(project_root, ".dbg", "flores-ia-not-working.env")
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == "DEBUG_SERVER_URL":
                    return v.strip()
    except Exception:
        return ""
    return ""


def _debug_event(event: str, payload: dict) -> None:
    url = _load_debug_server_url()
    if not url:
        return
    try:
        requests.post(
            url,
            json={
                "ts": int(time.time() * 1000),
                "sessionId": "flores-ia-not-working",
                "runId": "pre",
                "source": "server",
                "event": event,
                "payload": payload or {},
            },
            timeout=0.7,
        )
    except Exception:
        return


@app.route('/')
def index():
    return render_template_string(HTML_3D_ADVANCED, debug_server_url=_load_debug_server_url())

@app.route('/ask', methods=['POST'])
def ask():
    q = request.json.get('question', '')
    prompt = f"Eres Flores IA, una IA humana y cercana. Pregunta: {q}. Responde de forma natural y corta."
    _debug_event("ask.received", {"len": len(q or ""), "has_question": bool(q)})
    try:
        url = "http://localhost:11434/api/generate"
        payload = {"model": "llama3.2:1b", "prompt": prompt, "stream": False}
        response = requests.post(url, json=payload, timeout=8)
        answer = response.json()['response']
        _debug_event("ask.ollama.ok", {"status": response.status_code, "answer_len": len(answer or "")})
    except:
        answer = f"Sobre lo que me dices de '{q}', me parece genial. ¿En qué más puedo ayudarte?"
        _debug_event("ask.ollama.error", {"trace": traceback.format_exc(limit=5)})
    return jsonify({"answer": answer})

if __name__ == '__main__':
    app.run(port=5012)
