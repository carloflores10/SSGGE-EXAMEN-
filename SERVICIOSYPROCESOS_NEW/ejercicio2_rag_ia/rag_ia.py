import chromadb
import requests
import uuid

def obtener_respuesta_humana(contexto, pregunta):
    """
    Flores IA: Transforma cachos crudos en lenguaje natural.
    """
    prompt = f"Contexto: {contexto}\nPregunta: {pregunta}\nRespuesta humana corta y clara:"
    
    url = "http://localhost:11434/api/generate"
    payload = {"model": "llama3.2:1b", "prompt": prompt, "stream": False}
    
    try:
        response = requests.post(url, json=payload, timeout=5)
        return response.json()['response']
    except:
        # Modo simulación si Ollama no está activo
        return f"[FLORES IA]: Basándome en los datos, {contexto.lower()}"

def demo_rag_ia():
    print("--- Ejercicio 2: RAG + Flores IA (Cacho -> Humano) ---")
    
    client = chromadb.Client()
    collection = client.get_or_create_collection(name="flores_knowledge")
    
    # Datos de entrenamiento
    datos = ["El horario de oficina es de 9:00 a 18:00.", "El servidor principal se encuentra en Madrid."]
    collection.add(documents=datos, ids=[str(uuid.uuid4()) for _ in datos])
    
    pregunta = "¿A qué hora se puede ir a la oficina?"
    
    # 1. Recuperar cacho crudo
    res = collection.query(query_texts=[pregunta], n_results=1)
    cacho = res['documents'][0][0]
    print(f"Cacho recuperado: {cacho}")
    
    # 2. IA traduce a humano
    respuesta = obtener_respuesta_humana(cacho, pregunta)
    print(f"\nRespuesta final de FLORES IA:\n{respuesta}")

if __name__ == "__main__":
    demo_rag_ia()
