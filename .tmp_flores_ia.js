
        /* #region debug-point client-bootstrap */
        const DEBUG_SERVER_URL = "";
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
            pushFeed(msg);
        }

        function pushFeed(text) {
            const feed = document.getElementById('feed-body');
            if (!feed) return;
            const item = document.createElement('div');
            item.className = 'feed-item';
            item.innerHTML = `<span class="feed-dot"></span><span>${text}</span>`;
            feed.prepend(item);
            while (feed.children.length > 10) feed.removeChild(feed.lastChild);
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
                const ragPill = document.getElementById('rag-pill');
                const ragBody = document.getElementById('rag-body');
                if (ragPill) {
                    ragPill.classList.toggle('ok', isActive);
                    ragPill.classList.toggle('off', !isActive);
                    ragPill.textContent = isActive ? 'ON' : 'OFF';
                }
                const badgeRag = document.getElementById('badge-rag');
                if (badgeRag) badgeRag.textContent = isActive ? 'ON' : 'OFF';
                if (ragBody && !isActive) {
                    ragBody.textContent = 'Activa "Secure RAG" para ver aqui los chunks recuperados.';
                }
            }
            
            if (name === 'Turbo Mode') {
                // Aumentar velocidad de rotación si Turbo está activo
                window.rotationSpeed = isActive ? 0.05 : 0.005;
                const badgeMode = document.getElementById('badge-mode');
                if (badgeMode) badgeMode.textContent = isActive ? 'TURBO' : 'STANDARD';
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

        function quickAsk(text) {
            const input = document.getElementById('user-input');
            input.value = text;
            input.focus();
            showNotify('Prompt loaded');
        }

        function clearChat() {
            const chat = document.getElementById('chat');
            chat.innerHTML = `<div class="message ai">Listo. Chat limpio. ¿Qué quieres probar ahora?</div>`;
            const ragBody = document.getElementById('rag-body');
            if (ragBody) ragBody.textContent = 'Activa "Secure RAG" para ver aqui los chunks recuperados.';
            showNotify('Chat cleared');
        }

        async function ragStatus() {
            try {
                const res = await fetch('/rag/status', { cache: 'no-store' });
                const data = await res.json();
                const pill = document.getElementById('trainer-pill');
                const status = document.getElementById('trainer-status');
                if (pill) {
                    if (!data.rag_available) {
                        pill.className = 'pill bad';
                        pill.textContent = 'NO RAG';
                    } else if ((data.user_chunks || 0) > 0) {
                        pill.className = 'pill ok';
                        pill.textContent = `READY (${data.user_chunks})`;
                    } else {
                        pill.className = 'pill off';
                        pill.textContent = 'EMPTY';
                    }
                }
                if (status) {
                    if (!data.rag_available) {
                        status.textContent = "RAG no disponible: instala chromadb y reinicia.";
                    } else if ((data.user_chunks || 0) > 0) {
                        status.textContent = `RAG entrenado con ${data.user_chunks} chunks. Activa Secure RAG y pregunta en el chat.`;
                    } else {
                        status.textContent = "Pega texto y pulsa INDEX para entrenar tu RAG.";
                    }
                }
            } catch {}
        }

        async function ragIndex() {
            const ta = document.getElementById('trainer-text');
            const text = (ta && ta.value || '').trim();
            if (!text) {
                showNotify('Paste text first');
                return;
            }
            try {
                const res = await fetch('/rag/index', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ text })
                });
                const data = await res.json();
                if (data && data.ok) {
                    if (ta) ta.value = '';
                    showNotify(`RAG indexed: ${data.chunks}`);
                    pushFeed(`RAG trained: +${data.chunks} chunks`);
                } else {
                    showNotify('RAG index failed');
                }
            } catch {
                showNotify('RAG index error');
            }
            ragStatus();
        }

        async function ragClear() {
            try {
                const res = await fetch('/rag/clear', { method: 'POST' });
                const data = await res.json();
                if (data && data.ok) {
                    showNotify('RAG reset');
                    pushFeed('RAG reset');
                } else {
                    showNotify('RAG reset failed');
                }
            } catch {
                showNotify('RAG reset error');
            }
            ragStatus();
        }

        function ragSample() {
            const ta = document.getElementById('trainer-text');
            if (!ta) return;
            ta.value =
                "ERP: integra compras, ventas, almacén y contabilidad.\n" +
                "RAG: guarda documentos, genera embeddings, y recupera chunks por similitud.\n" +
                "ChromaDB: base de datos vectorial para almacenar embeddings y consultar por significado.\n" +
                "Chunking: partir textos largos para mejorar la precisión de la recuperación.";
            showNotify('Sample loaded');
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
            const badgeFps = document.getElementById('badge-fps');
            if (badgeFps) badgeFps.textContent = fps.toFixed(0);
            frameCount = 0;
            lastTime = now;
        }, 2000);

        async function refreshHealth() {
            try {
                const res = await fetch('/health', { cache: 'no-store' });
                const data = await res.json();
                const badgeAi = document.getElementById('badge-ai-text');
                const badgeAiLabel = document.getElementById('badge-ai');
                if (badgeAi) badgeAi.textContent = data.ollama_online ? 'ONLINE' : 'OFFLINE';
                if (badgeAiLabel) badgeAiLabel.style.color = data.ollama_online ? 'var(--cyan)' : '#ff6666';
            } catch {}
        }
        setInterval(refreshHealth, 5000);
        refreshHealth();
        ragStatus();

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
                const secureRag = document.getElementById('rag-module').classList.contains('active');
                const res = await fetch('/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question: text, secure_rag: secureRag})
                });
                /* #region debug-point client-ask-response */
                dbg("ask.response.meta", { ok: res.ok, status: res.status, ms: Math.round(performance.now() - t0) });
                /* #endregion debug-point client-ask-response */
                const data = await res.json();
                let extra = '';
                if (data && data.rag && data.rag.chunks && data.rag.chunks.length) {
                    const lines = data.rag.chunks.map((c, i) => `<div style="margin-top:6px; opacity:0.9">${i+1}. ${c}</div>`).join('');
                    extra = `<details style="margin-top:10px; font-size:12px; opacity:0.9"><summary style="cursor:pointer; color: var(--cyan)">Secure RAG: ver contexto (técnico)</summary><div style="margin-top:8px; line-height:1.35">${lines}</div></details>`;
                    const ragBody = document.getElementById('rag-body');
                    if (ragBody) ragBody.innerHTML = lines;
                }
                chat.innerHTML += `<div class="message ai">${data.answer}${extra}</div>`;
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
    
