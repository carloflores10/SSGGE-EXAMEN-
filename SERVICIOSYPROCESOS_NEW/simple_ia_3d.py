from flask import Flask, render_template_string, request, jsonify
import os
import re
import math
import hashlib
import uuid
import time
import traceback
import requests

app = Flask(__name__)

_RAG_CLIENT = None
_RAG_BASE_COLLECTION = None
_RAG_USER_COLLECTION = None
_RAG_READY = False


def _rag_tokenize(text: str) -> list[str]:
    text = (text or "").lower()
    text = re.sub(r"[^a-záéíóúüñ0-9\s]", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    tokens = [t for t in text.split(" ") if t]
    stop = {
        "a", "al", "algo", "como", "con", "contra", "cuando", "cual", "cuales",
        "de", "del", "desde", "donde", "dos", "el", "ella", "ellas", "ellos",
        "en", "entre", "era", "es", "esa", "ese", "eso", "esta", "este", "esto",
        "hay", "la", "las", "lo", "los", "mas", "me", "mi", "mis", "muy",
        "no", "o", "para", "pero", "por", "porque", "que", "se", "si", "sin",
        "su", "sus", "tal", "tambien", "te", "tu", "tus", "un", "una", "unas",
        "uno", "unos", "y", "ya",
    }
    out = []
    for t in tokens:
        if t in stop:
            continue
        if len(t) <= 2 and not t.isdigit():
            continue
        if t.endswith("s") and len(t) > 4:
            t = t[:-1]
        if t == "embeddings":
            t = "embedding"
        out.append(t)
    return out


def _rag_hash_embedding(text: str, dim: int = 128) -> list[float]:
    vec = [0.0] * dim
    tokens = _rag_tokenize(text)
    if not tokens:
        return vec
    for t in tokens:
        h_raw = hashlib.md5(t.encode("utf-8")).digest()
        h = int.from_bytes(h_raw[:8], byteorder="little", signed=False) % dim
        vec[h] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class _FloresEmbeddingFunction:
    def name(self):
        return "flores-hash-embeddings-v1"

    def get_config(self):
        return {"dim": 128}

    def __call__(self, input):
        if isinstance(input, str):
            return [_rag_hash_embedding(input)]
        return [_rag_hash_embedding(t) for t in input]

    def embed_documents(self, documents):
        return self(documents)

    def embed_query(self, input):
        if isinstance(input, str):
            return _rag_hash_embedding(input)
        return self(input)


_RAG_DOCS = [
    "En un RAG, primero guardamos documentos y luego recuperamos los fragmentos más relevantes para contestar.",
    "Los embeddings representan el significado del texto en números para poder compararlo por similitud semántica.",
    "ChromaDB es una base de datos vectorial que almacena embeddings y permite búsquedas por similitud.",
    "El chunking divide textos largos en trozos pequeños para mejorar precisión y mantener contexto útil.",
    "Un ERP integra procesos de empresa: compras, ventas, almacén, contabilidad y producción.",
    "Un CRM se centra en clientes: oportunidades, incidencias, seguimiento comercial y fidelización.",
    "Un cuadro de mando muestra KPIs como ventas, margen, pedidos pendientes y nivel de servicio.",
    "La trazabilidad en almacén controla stock, entradas, salidas y rotación de producto.",
]


def _ensure_rag_ready() -> bool:
    global _RAG_CLIENT, _RAG_BASE_COLLECTION, _RAG_USER_COLLECTION, _RAG_READY
    if _RAG_READY:
        return True
    try:
        import chromadb

        _RAG_CLIENT = chromadb.Client()
        collection = _RAG_CLIENT.get_or_create_collection(
            name="flores_rag_docs",
            embedding_function=_FloresEmbeddingFunction(),
        )

        try:
            existing = collection.count()
        except Exception:
            existing = 0

        if existing == 0:
            ids = [f"doc_{i}" for i in range(len(_RAG_DOCS))]
            collection.add(documents=_RAG_DOCS, ids=ids)

        _RAG_BASE_COLLECTION = collection
        _RAG_USER_COLLECTION = None
        _RAG_READY = True
        _debug_event("rag.ready", {"docs": len(_RAG_DOCS)})
        return True
    except Exception:
        _debug_event("rag.unavailable", {"trace": traceback.format_exc(limit=3)})
        _RAG_READY = False
        _RAG_CLIENT = None
        _RAG_BASE_COLLECTION = None
        _RAG_USER_COLLECTION = None
        return False


def _get_user_collection(create: bool = True):
    global _RAG_USER_COLLECTION
    if not _ensure_rag_ready() or _RAG_CLIENT is None:
        return None
    if _RAG_USER_COLLECTION is not None:
        return _RAG_USER_COLLECTION
    if not create:
        return None
    _RAG_USER_COLLECTION = _RAG_CLIENT.get_or_create_collection(
        name="flores_rag_user",
        embedding_function=_FloresEmbeddingFunction(),
    )
    return _RAG_USER_COLLECTION


def _chunk_text_user(text: str, max_words: int = 60, overlap: int = 10) -> list[str]:
    raw_lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    raw = "\n".join(raw_lines).strip()
    if not raw:
        return []
    words = _rag_tokenize(raw)
    if not words:
        return []
    chunks = []
    i = 0
    step = max(1, max_words - overlap)
    while i < len(words):
        chunk_words = words[i:i + max_words]
        if not chunk_words:
            break
        chunks.append(" ".join(chunk_words))
        i += step
    return chunks[:200]


def _rag_query(question: str, n_results: int = 3) -> dict:
    if not _ensure_rag_ready() or _RAG_BASE_COLLECTION is None:
        return {"chunks": [], "distances": [], "sources": [], "enabled": False}
    try:
        t0 = time.time()
        chunks = []
        dists = []
        sources = []

        user_col = _get_user_collection(create=False)
        if user_col is not None:
            try:
                user_count = user_col.count()
            except Exception:
                user_count = 0
            if user_count > 0:
                res_u = user_col.query(query_texts=[question], n_results=min(n_results, user_count))
                u_chunks = (res_u.get("documents") or [[]])[0] or []
                u_dists = (res_u.get("distances") or [[]])[0] or []
                for i in range(len(u_chunks)):
                    chunks.append(u_chunks[i])
                    dists.append(u_dists[i] if i < len(u_dists) else None)
                    sources.append("user")

        if len(chunks) < n_results:
            res_b = _RAG_BASE_COLLECTION.query(query_texts=[question], n_results=(n_results - len(chunks)))
            b_chunks = (res_b.get("documents") or [[]])[0] or []
            b_dists = (res_b.get("distances") or [[]])[0] or []
            for i in range(len(b_chunks)):
                chunks.append(b_chunks[i])
                dists.append(b_dists[i] if i < len(b_dists) else None)
                sources.append("base")

        _debug_event(
            "rag.query.ok",
            {"ms": int((time.time() - t0) * 1000), "n": len(chunks)},
        )
        return {"chunks": chunks, "distances": dists, "sources": sources, "enabled": True}
    except Exception:
        _debug_event("rag.query.error", {"trace": traceback.format_exc(limit=5)})
        return {"chunks": [], "distances": [], "sources": [], "enabled": False}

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

        .top-strip {
            position: fixed;
            top: 92px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 40;
            width: min(980px, calc(100vw - 40px));
            pointer-events: none;
            display: flex;
            justify-content: center;
            gap: 10px;
            opacity: 0.95;
        }
        .top-badge {
            pointer-events: none;
            font-size: 10px;
            letter-spacing: 3px;
            text-transform: uppercase;
            padding: 8px 12px;
            border-radius: 999px;
            border: 1px solid rgba(255,255,255,0.10);
            background: rgba(0,0,0,0.22);
            backdrop-filter: blur(10px);
        }
        .top-badge strong { color: var(--cyan); font-weight: 800; }
        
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

        .quick-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
        .btn-quick {
            background: rgba(255,255,255,0.05);
            border: 1px solid var(--glass-border);
            color: white;
            padding: 8px 10px;
            border-radius: 12px;
            cursor: pointer;
            font-size: 10px;
            transition: 0.25s;
            text-align: left;
            line-height: 1.2;
        }
        .btn-quick:hover { box-shadow: 0 0 14px rgba(0,255,255,0.18); border-color: rgba(255,255,255,0.16); transform: translateY(-1px); }

        .action-row { display: flex; gap: 10px; margin-top: 10px; }
        .btn-mini {
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.10);
            color: white;
            padding: 8px 10px;
            border-radius: 12px;
            cursor: pointer;
            font-size: 11px;
            transition: 0.25s;
            flex: 1;
        }
        .btn-mini:hover { transform: translateY(-1px); border-color: rgba(255,255,255,0.18); box-shadow: 0 0 16px rgba(0,255,255,0.14); }
        .btn-mini.primary { background: rgba(0,255,255,0.14); border-color: rgba(0,255,255,0.25); }
        .btn-mini.danger { background: rgba(255,70,70,0.12); border-color: rgba(255,70,70,0.25); }
        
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
        
        .aux-panels {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-top: 12px;
            pointer-events: auto;
        }
        .mini-panel {
            background: rgba(0,0,0,0.18);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 12px;
            overflow: hidden;
            min-height: 86px;
        }
        .mini-panel.full { grid-column: 1 / -1; }
        .mini-title {
            font-size: 10px;
            letter-spacing: 3px;
            text-transform: uppercase;
            opacity: 0.6;
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        .mini-body {
            font-size: 12px;
            opacity: 0.9;
            line-height: 1.35;
            max-height: 120px;
            overflow: auto;
        }
        .mini-controls { display: flex; gap: 10px; margin-top: 10px; }
        .mini-controls button { flex: 1; }
        .rag-text {
            width: 100%;
            background: rgba(255,255,255,0.04);
            border: 1px solid rgba(255,255,255,0.10);
            color: rgba(255,255,255,0.92);
            border-radius: 12px;
            padding: 10px;
            outline: none;
            resize: vertical;
            min-height: 76px;
            font-size: 12px;
            line-height: 1.35;
        }
        .mini-body code {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
            font-size: 11px;
            opacity: 0.9;
        }
        .pill {
            font-size: 10px;
            padding: 4px 8px;
            border-radius: 999px;
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.08);
        }
        .pill.ok { color: #00ff88; border-color: rgba(0,255,136,0.25); background: rgba(0,255,136,0.08); }
        .pill.warn { color: #ffc850; border-color: rgba(255,200,80,0.25); background: rgba(255,200,80,0.08); }
        .pill.bad { color: #ff6666; border-color: rgba(255,102,102,0.25); background: rgba(255,102,102,0.08); }
        .pill.off { color: rgba(255,255,255,0.75); }
        .feed-item {
            display: flex;
            gap: 8px;
            margin-bottom: 6px;
            opacity: 0.95;
        }
        .feed-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--cyan);
            margin-top: 6px;
            flex: 0 0 auto;
            box-shadow: 0 0 12px rgba(0,255,255,0.35);
        }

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
    <div class="top-strip">
        <div class="top-badge"><strong id="badge-ai">AI</strong> <span id="badge-ai-text">BOOT</span></div>
        <div class="top-badge"><strong>RAG</strong> <span id="badge-rag">OFF</span></div>
        <div class="top-badge"><strong>FPS</strong> <span id="badge-fps">--</span></div>
        <div class="top-badge"><strong>MODE</strong> <span id="badge-mode">STANDARD</span></div>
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

            <h3 style="margin-top: 18px;">Quick Prompts</h3>
            <div class="quick-grid">
                <button class="btn-quick" onclick="quickAsk('¿Qué es un ERP?')">ERP<br><span style="opacity:0.6">definición</span></button>
                <button class="btn-quick" onclick="quickAsk('¿Qué es un embedding?')">Embedding<br><span style="opacity:0.6">RAG</span></button>
                <button class="btn-quick" onclick="quickAsk('Explícame MCP con un ejemplo')">MCP<br><span style="opacity:0.6">app ↔ IA</span></button>
                <button class="btn-quick" onclick="quickAsk('Dame 3 KPIs para ventas')">KPIs<br><span style="opacity:0.6">dashboard</span></button>
            </div>
            <div class="action-row">
                <button class="btn-mini primary" onclick="quickAsk('Activa Secure RAG y dime: ¿qué es ChromaDB?')">RAG Demo</button>
                <button class="btn-mini danger" onclick="clearChat()">Clear</button>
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

            <div class="aux-panels">
                <div class="mini-panel" id="rag-panel">
                    <div class="mini-title">
                        <span>Secure RAG Context</span>
                        <span class="pill off" id="rag-pill">OFF</span>
                    </div>
                    <div class="mini-body" id="rag-body">Activa "Secure RAG" para ver aqui los chunks recuperados.</div>
                </div>
                <div class="mini-panel" id="feed-panel">
                    <div class="mini-title">
                        <span>System Feed</span>
                        <span class="pill ok" id="feed-pill">LIVE</span>
                    </div>
                    <div class="mini-body" id="feed-body"></div>
                </div>
                <div class="mini-panel full" id="trainer-panel">
                    <div class="mini-title">
                        <span>RAG Trainer</span>
                        <span class="pill off" id="trainer-pill">EMPTY</span>
                    </div>
                    <textarea id="trainer-text" class="rag-text" placeholder="Pega aqui tu texto (apuntes, manual, explicacion...). Luego pulsa INDEX para entrenar tu RAG."></textarea>
                    <div class="mini-controls">
                        <button class="btn-mini primary" type="button" onclick="ragIndex()">INDEX</button>
                        <button class="btn-mini" type="button" onclick="ragSample()">SAMPLE</button>
                        <button class="btn-mini danger" type="button" onclick="ragClear()">RESET</button>
                    </div>
                    <div class="mini-body" id="trainer-status" style="margin-top:10px;">Tu RAG todavía no tiene contenido.</div>
                </div>
            </div>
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
                "ERP: integra compras, ventas, almacén y contabilidad.\\n" +
                "RAG: guarda documentos, genera embeddings, y recupera chunks por similitud.\\n" +
                "ChromaDB: base de datos vectorial para almacenar embeddings y consultar por significado.\\n" +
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
    debug_server_url = _load_debug_server_url() if request.args.get("debug") == "1" else ""
    return render_template_string(HTML_3D_ADVANCED, debug_server_url=debug_server_url)


@app.route('/health')
def health():
    ollama_online = False
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=0.7)
        ollama_online = r.status_code == 200
    except Exception:
        ollama_online = False
    return jsonify({"ollama_online": ollama_online})

@app.route('/rag/status')
def rag_status():
    rag_available = _ensure_rag_ready()
    user_chunks = 0
    if rag_available:
        col = _get_user_collection(create=False)
        if col is not None:
            try:
                user_chunks = col.count()
            except Exception:
                user_chunks = 0
    return jsonify({"rag_available": rag_available, "user_chunks": user_chunks})


@app.route('/rag/index', methods=['POST'])
def rag_index():
    payload = request.json or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400
    if len(text) > 50000:
        return jsonify({"ok": False, "error": "too_large"}), 400
    if not _ensure_rag_ready():
        return jsonify({"ok": False, "error": "rag_unavailable"}), 500

    col = _get_user_collection(create=True)
    if col is None:
        return jsonify({"ok": False, "error": "rag_unavailable"}), 500

    chunks = _chunk_text_user(text, max_words=70, overlap=12)
    if not chunks:
        return jsonify({"ok": False, "error": "no_chunks"}), 400

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"source": "user", "ts": int(time.time())} for _ in chunks]
    col.add(documents=chunks, ids=ids, metadatas=metadatas)

    _debug_event("rag.index.ok", {"chunks": len(chunks)})
    return jsonify({"ok": True, "chunks": len(chunks)})


@app.route('/rag/clear', methods=['POST'])
def rag_clear():
    global _RAG_USER_COLLECTION
    if not _ensure_rag_ready() or _RAG_CLIENT is None:
        return jsonify({"ok": False, "error": "rag_unavailable"}), 500
    try:
        _RAG_CLIENT.delete_collection("flores_rag_user")
    except Exception:
        pass
    _RAG_USER_COLLECTION = None
    _debug_event("rag.clear.ok", {})
    return jsonify({"ok": True})

@app.route('/ask', methods=['POST'])
def ask():
    q = request.json.get('question', '')
    secure_rag = bool(request.json.get("secure_rag", False))
    rag = {"chunks": [], "distances": [], "enabled": False}
    rag = {"chunks": [], "distances": [], "enabled": False}
    if secure_rag and q:
        rag = _rag_query(q, n_results=3)

    context = ""
    if rag.get("enabled") and rag.get("chunks"):
        context_lines = "\n".join([f"- {c}" for c in rag["chunks"]])
        context = (
            "\n\nContexto recuperado (RAG):\n"
            f"{context_lines}\n\n"
            "Instrucciones:\n"
            "- NO muestres los chunks crudos.\n"
            "- Resume y responde en español claro y humano.\n"
            "- Si el contexto no contiene la respuesta, dilo y responde general.\n"
        )

    prompt = (
        "Eres Flores IA. Tu trabajo es transformar información técnica en texto humano y útil.\n"
        "Responde con tono natural, sin listar el contexto crudo.\n\n"
        f"Pregunta: {q}"
        f"{context}"
    )
    _debug_event("ask.received", {"len": len(q or ""), "has_question": bool(q)})
    try:
        url = "http://localhost:11434/api/generate"
        payload = {"model": "llama3.2:1b", "prompt": prompt, "stream": False}
        response = requests.post(url, json=payload, timeout=8)
        answer = response.json()['response']
        _debug_event("ask.ollama.ok", {"status": response.status_code, "answer_len": len(answer or "")})
    except:
        if rag.get("enabled") and rag.get("chunks"):
            answer = "En resumen: " + " ".join(rag["chunks"][:2])
        else:
            answer = f"Sobre lo que me dices de '{q}', me parece genial. ¿En qué más puedo ayudarte?"
        _debug_event("ask.ollama.error", {"trace": traceback.format_exc(limit=5)})
    return jsonify({"answer": answer, "rag": rag})

if __name__ == '__main__':
    app.run(port=5012)
