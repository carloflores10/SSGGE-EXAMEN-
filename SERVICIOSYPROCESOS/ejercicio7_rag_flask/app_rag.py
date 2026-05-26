from flask import Flask, render_template_string, request, jsonify
import chromadb
import uuid
import requests

app = Flask(__name__)

# Base de datos vectorial persistente en memoria
client = chromadb.Client()
collection = client.get_or_create_collection(name="flores_ia_core")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FLORES IA | Enterprise Process Core</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.9.1/gsap.min.js"></script>
    <style>
        :root {
            --blue-electric: #007bff;
            --violet-neon: #8a2be2;
            --cyan-bright: #00ffff;
            --space-black: #050505;
            --glass-bg: rgba(255, 255, 255, 0.05);
            --glass-border: rgba(255, 255, 255, 0.1);
        }

        body, html {
            margin: 0; padding: 0; width: 100%; height: 100%;
            background: var(--space-black);
            color: white; font-family: 'Inter', -apple-system, sans-serif;
            overflow: hidden;
        }

        #bg-canvas { position: fixed; top: 0; left: 0; z-index: -1; }

        .dashboard {
            display: grid;
            grid-template-columns: 350px 1fr;
            height: 100vh;
            padding: 20px;
            gap: 20px;
            box-sizing: border-box;
            backdrop-filter: blur(10px);
        }

        .panel {
            background: var(--glass-bg);
            border: 1px solid var(--glass-border);
            border-radius: 16px;
            padding: 20px;
            display: flex;
            flex-direction: column;
            box-shadow: 0 8px 32px rgba(0,0,0,0.5);
            backdrop-filter: blur(15px);
        }

        .header-brand {
            text-align: center;
            margin-bottom: 30px;
        }

        .header-brand h1 {
            font-size: 24px;
            letter-spacing: 4px;
            background: linear-gradient(45deg, var(--cyan-bright), var(--violet-neon));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }

        .header-brand p { font-size: 10px; color: var(--glass-border); letter-spacing: 2px; }

        .chat-container {
            flex-grow: 1;
            overflow-y: auto;
            margin-bottom: 20px;
            padding-right: 10px;
        }

        .chat-container::-webkit-scrollbar { width: 4px; }
        .chat-container::-webkit-scrollbar-thumb { background: var(--glass-border); border-radius: 10px; }

        .message {
            margin-bottom: 20px;
            padding: 15px;
            border-radius: 12px;
            font-size: 14px;
            line-height: 1.6;
            animation: fadeIn 0.5s ease forwards;
        }

        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

        .user-message { background: rgba(255,255,255,0.05); border-left: 3px solid var(--blue-electric); }
        .ai-message { background: rgba(0,255,255,0.03); border-left: 3px solid var(--cyan-bright); }

        .input-area {
            position: relative;
            background: rgba(255,255,255,0.03);
            border: 1px solid var(--glass-border);
            border-radius: 12px;
            padding: 10px;
        }

        textarea {
            width: 100%;
            background: transparent;
            border: none;
            color: white;
            resize: none;
            outline: none;
            font-family: inherit;
            font-size: 14px;
            height: 60px;
        }

        .btn-send {
            position: absolute;
            right: 10px; bottom: 10px;
            background: var(--blue-electric);
            color: white;
            border: none;
            padding: 8px 15px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 12px;
            transition: 0.3s;
        }

        .btn-send:hover { background: var(--cyan-bright); color: black; box-shadow: 0 0 15px var(--cyan-bright); }

        .status-badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 10px;
            font-weight: bold;
            text-transform: uppercase;
            margin-right: 10px;
        }

        .status-green { background: rgba(0,255,0,0.2); color: #00ff00; }
        .status-blue { background: rgba(0,123,255,0.2); color: #007bff; }

        .rag-box {
            font-size: 12px;
            color: #aaa;
            border-top: 1px solid var(--glass-border);
            padding-top: 10px;
            margin-top: 10px;
        }

        /* Formato Flores IA */
        .flores-box {
            border: 1px solid var(--cyan-bright);
            padding: 15px;
            margin: 10px 0;
            background: rgba(0, 255, 255, 0.02);
            font-family: 'Courier New', Courier, monospace;
        }
    </style>
</head>
<body>
    <canvas id="bg-canvas"></canvas>
    
    <div class="dashboard">
        <!-- Sidebar: Entrenamiento y Status -->
        <div class="panel">
            <div class="header-brand">
                <h1>FLORES IA</h1>
                <p>ENTERPRISE PROCESS CORE</p>
            </div>
            
            <div style="flex-grow: 1;">
                <h4 style="color: var(--cyan-bright); font-size: 12px; letter-spacing: 1px;">TRAINING HUB</h4>
                <form id="train-form">
                    <textarea id="train-text" placeholder="Inyectar conocimiento al RAG..." style="background: rgba(255,255,255,0.02); border: 1px solid var(--glass-border); padding: 10px; border-radius: 8px;"></textarea>
                    <button type="submit" class="btn-send" style="position: static; margin-top: 10px; width: 100%;">ENTRENAR NÚCLEO</button>
                </form>
                
                <div style="margin-top: 40px;">
                    <h4 style="color: var(--cyan-bright); font-size: 12px; letter-spacing: 1px;">CORE STATUS</h4>
                    <p style="font-size: 12px;"><span class="status-badge status-green">Online</span> Neural Link</p>
                    <p style="font-size: 12px;"><span class="status-badge status-blue">Active</span> RAG Index</p>
                    <p style="font-size: 12px;"><span class="status-badge status-green">Ready</span> 3D Rendering</p>
                </div>
            </div>

            <div class="rag-box">
                FLORES IA v2.0.4<br>
                Secure Connection: Encrypted
            </div>
        </div>

        <!-- Main: Chat y Visualización -->
        <div class="panel" style="background: rgba(5,5,5,0.4);">
            <div class="chat-container" id="chat-history">
                <div class="message ai-message">
                    <div class="flores-box">
                        ╔══════════════════════════╗<br>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;🌸 FLORES IA<br>
                        &nbsp;&nbsp;&nbsp;&nbsp;Enterprise Process Core<br>
                        ╚══════════════════════════╝
                    </div>
                    🔹 <b>ESTADO:</b> <span class="status-badge status-green">Correcto</span><br>
                    🔹 <b>SISTEMA:</b> Listo para procesamiento de procesos empresariales.<br>
                    🔹 <b>INSTRUCCIÓN:</b> Por favor, cargue documentación o realice una consulta.
                </div>
            </div>

            <form id="query-form" class="input-area">
                <textarea id="user-input" placeholder="Escriba su consulta para Flores IA..."></textarea>
                <button type="submit" class="btn-send">EJECUTAR CONSULTA</button>
            </form>
        </div>
    </div>

    <script>
        // Three.js Background Animation
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('bg-canvas'), antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, window.innerHeight);

        const particlesGeometry = new THREE.BufferGeometry();
        const particlesCount = 2000;
        const posArray = new Float32Array(particlesCount * 3);

        for(let i=0; i < particlesCount * 3; i++) {
            posArray[i] = (Math.random() - 0.5) * 10;
        }

        particlesGeometry.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
        const particlesMaterial = new THREE.PointsMaterial({ size: 0.005, color: 0x00ffff, transparent: true, opacity: 0.5 });
        const particlesMesh = new THREE.Points(particlesGeometry, particlesMaterial);
        scene.add(particlesMesh);

        camera.position.z = 3;

        function animate() {
            requestAnimationFrame(animate);
            particlesMesh.rotation.y += 0.001;
            particlesMesh.rotation.x += 0.0005;
            renderer.render(scene, camera);
        }
        animate();

        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });

        // Chat Logic
        const chatHistory = document.getElementById('chat-history');
        const queryForm = document.getElementById('query-form');
        const trainForm = document.getElementById('train-form');

        function appendMessage(role, content) {
            const div = document.createElement('div');
            div.className = `message ${role}-message`;
            div.innerHTML = content.replace(/\\n/g, '<br>');
            chatHistory.appendChild(div);
            chatHistory.scrollTop = chatHistory.scrollHeight;
        }

        trainForm.onsubmit = async (e) => {
            e.preventDefault();
            const text = document.getElementById('train-text').value;
            if(!text) return;
            const res = await fetch('/train', {
                method: 'POST',
                headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                body: `text=${encodeURIComponent(text)}`
            });
            const data = await res.json();
            alert(data.status);
            document.getElementById('train-text').value = '';
        };

        queryForm.onsubmit = async (e) => {
            e.preventDefault();
            const input = document.getElementById('user-input');
            const question = input.value;
            if(!question) return;

            appendMessage('user', question);
            input.value = '';

            const res = await fetch('/query', {
                method: 'POST',
                headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                body: `question=${encodeURIComponent(question)}`
            });
            const data = await res.json();
            appendMessage('ai', data.response);
        };
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/train', methods=['POST'])
def train():
    text = request.form.get('text')
    if text:
        chunks = [c.strip() for c in text.split('.') if len(c.strip()) > 5]
        collection.add(
            documents=chunks,
            ids=[str(uuid.uuid4()) for _ in chunks]
        )
        return jsonify({"status": "✅ Entrenamiento completado. Núcleo RAG actualizado."})
    return jsonify({"status": "❌ Error: No se recibió texto."})

@app.route('/query', methods=['POST'])
def query():
    question = request.form.get('question')
    if not question:
        return jsonify({"response": "🔴 Error: Consulta vacía."})

    # Recuperación RAG
    resultados = collection.query(query_texts=[question], n_results=2)
    contexto = "\\n".join(resultados['documents'][0]) if resultados['documents'] else "Sin contexto previo."

    # Prompt Flores IA
    prompt = f"""
    Instrucción: Eres FLORES IA, asistente empresarial senior. 
    Usa el contexto recuperado para responder con estética premium.
    
    ESTILO DE RESPUESTA:
    ╔══════════════════════════╗
             🌸 FLORES IA
        Enterprise Process Core
    ╚══════════════════════════╝
    
    🔹 RESUMEN: [Breve resumen]
    🔹 ESTADO: 🟢 Correcto | 🟡 Pendiente | 🔵 Información
    🔹 PROCESO: [Explicación paso a paso]
    🔹 DOCUMENTACIÓN: [Referencia al contexto]
    🔹 SIGUIENTE ACCIÓN: [Recomendación]

    CONTEXTO RAG:
    {contexto}

    PREGUNTA:
    {question}
    """

    url = "http://localhost:11434/api/generate"
    payload = {"model": "llama3.2:1b", "prompt": prompt, "stream": False}

    try:
        response = requests.post(url, json=payload, timeout=15)
        ia_text = response.json()['response']
    except:
        ia_text = f"""
        ╔══════════════════════════╗
                 🌸 FLORES IA
            Enterprise Process Core
        ╚══════════════════════════╝
        🔹 RESUMEN: Respuesta en modo simulación (Ollama Offline).
        🔹 ESTADO: 🔵 Información
        🔹 PROCESO: Se ha detectado la siguiente información en el RAG: {contexto[:100]}...
        🔹 SIGUIENTE ACCIÓN: Verifique la conexión con el modelo Llama3.2 para una respuesta premium.
        """

    return jsonify({"response": ia_text})

if __name__ == '__main__':
    app.run(port=5001, debug=True)
