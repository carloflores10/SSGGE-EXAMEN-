import math
import re
import sys
import uuid
import hashlib


INTRO = (
    "En este ejercicio demuestro un RAG de forma clara: cojo un texto grande, lo parto en trozos (chunks), "
    "calculo embeddings para cada chunk, los guardo en una base vectorial (ChromaDB) y luego hago una consulta. "
    "La base me devuelve los chunks más parecidos por significado para justificar que la recuperación funciona.\n"
)


def _tokenize(text: str) -> list[str]:
    text = text.lower()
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


def _hash_embedding(text: str, dim: int = 128) -> list[float]:
    vec = [0.0] * dim
    tokens = _tokenize(text)
    if not tokens:
        return vec
    for t in tokens:
        h_raw = hashlib.md5(t.encode("utf-8")).digest()
        h = int.from_bytes(h_raw[:8], byteorder="little", signed=False) % dim
        vec[h] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class TinyHashEmbeddingFunction:
    def __call__(self, input):
        if isinstance(input, str):
            return [_hash_embedding(input)]
        return [_hash_embedding(t) for t in input]

    def embed_documents(self, documents):
        return self(documents)

    def embed_query(self, input):
        if isinstance(input, str):
            return _hash_embedding(input)
        return self(input)


def _chunk_text(text: str, max_words: int = 40) -> list[str]:
    words = _tokenize(text)
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words:
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def demo_rag(pregunta: str, n_results: int = 3) -> None:
    try:
        import chromadb
    except Exception:
        print("ERROR: No tienes instalado 'chromadb'.")
        print("Instálalo con:  pip3 install chromadb")
        sys.exit(1)

    print("--- Ejercicio 5: RAG (Embeddings + ChromaDB + Query por similitud) ---\n")
    print(INTRO)

    texto = """
    En Sistemas de Gestión Empresarial, un ERP integra procesos como compras, ventas, almacén y contabilidad.
    Un CRM se centra en clientes: oportunidades, incidencias y seguimiento comercial.
    La trazabilidad en almacén ayuda a controlar stock, entradas/salidas y rotación de producto.
    Un cuadro de mando permite ver KPIs: ventas, margen, pedidos pendientes y nivel de servicio.
    En un RAG, primero guardamos documentos y luego recuperamos los fragmentos más relevantes para contestar.
    Los embeddings son una forma de representar el significado del texto en números para poder compararlo.
    Las bases vectoriales como ChromaDB almacenan esos vectores y permiten buscar por similitud semántica.
    El chunking consiste en dividir textos grandes en trozos pequeños para mejorar la precisión de la búsqueda.
    """

    chunks = [c.strip() for c in texto.strip().splitlines() if c.strip()]
    print(f"Texto original: {len(texto.strip())} caracteres")
    print(f"Chunks generados: {len(chunks)}")
    print("Ejemplo de chunk:", chunks[0] if chunks else "(vacío)")
    print()

    client = chromadb.Client()
    collection = client.create_collection(
        name="ssgge_docs",
        embedding_function=TinyHashEmbeddingFunction(),
    )

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"chunk_index": i} for i in range(len(chunks))]
    collection.add(documents=chunks, ids=ids, metadatas=metadatas)

    print(f"Consulta: {pregunta}\n")
    res = collection.query(query_texts=[pregunta], n_results=n_results)

    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]

    print("Resultado: chunks más similares (top):\n")
    for i, doc in enumerate(docs):
        meta = metas[i] if i < len(metas) else {}
        dist = dists[i] if i < len(dists) else None
        dist_txt = f"{dist:.4f}" if isinstance(dist, (int, float)) else "-"
        print(f"{i+1}) chunk_index={meta.get('chunk_index', '-')}, distancia={dist_txt}")
        print(f"   {doc}\n")


if __name__ == "__main__":
    pregunta = "¿Qué es un embedding y para qué sirve en un RAG?"
    if len(sys.argv) > 1:
        pregunta = " ".join(sys.argv[1:]).strip() or pregunta
    demo_rag(pregunta=pregunta, n_results=3)
