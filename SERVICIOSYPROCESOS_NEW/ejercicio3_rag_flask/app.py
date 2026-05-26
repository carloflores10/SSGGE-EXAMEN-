from flask import Flask, render_template_string, request, jsonify
import chromadb
import uuid
import requests

app = Flask(__name__)
client = chromadb.Client()
collection = client.get_or_create_collection(name="flores_brain")

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>FLORES IA - Central de Inteligencia</title>
    <style>
        :root {
            --cyan: #00ffff;
            --dark-bg: #050505;
            --panel-bg: #0a0a0a;
            --text-color: #e0e0e0;
        }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: var(--dark-bg); color: var(--text-color); margin: 0; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
        header { background: var(--panel-bg); padding: 20px; border-bottom: 1px solid var(--cyan); text-align: center; box-shadow: 0 0 20px rgba(0,255,255,0.1); }
        h1 { margin: 0; color: var(--cyan); letter-spacing: 5px; font-size: 24px; text-transform: uppercase; }
        
        .main-container { display: flex; flex: 1; overflow: hidden; }
        
        /* Sidebar Entrenamiento */
        .sidebar { width: 300px; background: var(--panel-bg); padding: 20px; border-right: 1px solid #333; display: flex; flex-direction: column; gap: 20px; }
        .sidebar h3 { font-size: 12px; text-transform: uppercase; opacity: 0.6; letter-spacing: 2px; }
        textarea { width: 100%; height: 100px; background: #111; color: white; border: 1px solid #333; padding: 10px; border-radius: 8px; resize: none; }
        .btn-train { background: transparent; color: var(--cyan); border: 1px solid var(--cyan); padding: 10px; cursor: pointer; border-radius: 8px; transition: 0.3s; font-weight: bold; }
        .btn-train:hover { background: var(--cyan); color: black; box-shadow: 0 0 15px var(--cyan); }

        /* Chat Area */
        .chat-area { flex: 1; display: flex; flex-direction: column; padding: 20px; position: relative; }
        .chat-history { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 15px; padding-bottom: 80px; }
        .message { max-width: 80%; padding: 15px; border-radius: 15px; font-size: 14px; line-height: 1.5; }
        .user-msg { align-self: flex-end; background: #007bff20; border: 1px solid #007bff40; }
        .ai-msg { align-self: flex-start; background: #00ffff05; border: 1px solid #00ffff20; border-left: 4px solid var(--cyan); }
        
        .input-container { position: absolute; bottom: 20px; left: 20px; right: 20px; background: #111; border-radius: 15px; display: flex; padding: 10px; border: 1px solid #333; }
        .input-container input { flex: 1; background: transparent; border: none; color: white; padding: 10px; outline: none; }
        .btn-send { background: var(--cyan); color: black; border: none; padding: 10px 20px; border-radius: 10px; cursor: pointer; font-weight: bold; }
        
        .status { font-size: 10px; text-transform: uppercase; color: #555; margin-top: 10px; text-align: center; }
        
        /* Custom Scrollbar */
        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-thumb { background: #333; border-radius: 10px; }
    </style>
</head>
<body>
    <header>
        <h1>FLORES IA CORE</h1>
    </header>
    
    <div class="main-container">
        <div class="sidebar">
            <h3>Entrenar Núcleo RAG</h3>
            <p style="font-size: 11px; opacity: 0.5;">Inyecta conocimiento técnico para que Flores IA lo utilice en sus respuestas.</p>
            <form action="/train" method="post">
                <textarea name="text" placeholder="Escribe o pega aquí la información técnica..."></textarea>
                <button type="submit" class="btn-train">ENTRENAR NÚCLEO</button>
            </form>
            <div style="margin-top: auto; font-size: 10px; opacity: 0.3;">
                STATUS: NEURAL LINK ACTIVE<br>
                SECURE RAG ENABLED
            </div>
        </div>
        
        <div class="chat-area">
            <div class="chat-history" id="chat">
                {% for msg in history %}
                    <div class="message {{ 'user-msg' if msg.role == 'user' else 'ai-msg' }}">
                        {{ msg.content }}
                    </div>
                {% endfor %}
            </div>
            
            <form action="/query" method="post" class="input-container">
                <input name="q" placeholder="Pregúntale lo que quieras a Flores IA..." autocomplete="off">
                <button class="btn-send">ENVIAR</button>
            </form>
        </div>
    </div>

    <script>
        // Auto scroll al final del chat
        const chat = document.getElementById('chat');
        chat.scrollTop = chat.scrollHeight;
    </script>
</body>
</html>
"""

# Memoria de conversación global (para el examen)
chat_history = [
    {"role": "assistant", "content": "¡Hola! Soy Flores IA. Estoy lista para conversar contigo. Puedes preguntarme cualquier cosa o entrenarme usando el panel de la izquierda."}
]

@app.route('/')
def index():
    return render_template_string(HTML, history=chat_history)

@app.route('/train', methods=['POST'])
def train():
    txt = request.form.get('text')
    if txt:
        collection.add(documents=[txt], ids=[str(uuid.uuid4())])
        chat_history.append({"role": "assistant", "content": "✅ He recibido la información y he actualizado mi base de conocimientos. ¡Ya puedes preguntarme sobre ello!"})
    return index()

@app.route('/query', methods=['POST'])
def query():
    q = request.form.get('q')
    if not q: return index()
    
    chat_history.append({"role": "user", "content": q})
    
    # 1. Buscar en RAG (Conocimiento entrenado)
    rag_res = collection.query(query_texts=[q], n_results=1)
    contexto = rag_res['documents'][0][0] if rag_res['documents'] and rag_res['documents'][0] else ""
    
    # 2. Llamada a IA Real (Ollama/Llama3)
    url = "http://localhost:11434/api/generate"
    
    # Prompt optimizado para ser humano
    prompt = f"Eres Flores IA, una inteligencia artificial cercana, inteligente y natural. CONOCIMIENTO RAG: {contexto if contexto else 'No hay datos específicos, responde de forma general.'}. PREGUNTA DEL USUARIO: {q}. Responde de forma natural, humana y evita sonar como un robot. Si tienes datos del RAG, úsalos."
    
    try:
        payload = {"model": "llama3.2:1b", "prompt": prompt, "stream": False}
        response = requests.post(url, json=payload, timeout=10)
        ai_response = response.json()['response']
    except:
        # Fallback humano si la IA local no responde
        if contexto:
            ai_response = f"Basándome en lo que me has enseñado, te cuento que {contexto.lower()}. ¿Te gustaría saber algo más sobre esto?"
        else:
            ai_response = "¡Hola! Pues ahora mismo no tengo datos específicos sobre eso en mi memoria entrenada, pero suena interesante. ¿Podrías darme más detalles o entrenarme con algo de texto?"

    chat_history.append({"role": "assistant", "content": ai_response})
    return index()

if __name__ == '__main__':
    print("Iniciando Flores IA en el puerto 5008...")
    app.run(port=5008)
