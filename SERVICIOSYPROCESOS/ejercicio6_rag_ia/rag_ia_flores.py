import chromadb
import requests
import uuid

def obtener_respuesta_ia(cachos, pregunta):
    """
    Flores IA: Toma los cachos crudos y los convierte en una respuesta humana.
    """
    contexto = "\n".join(cachos)
    prompt = f"""
    Instrucción: Eres Flores IA. Responde a la pregunta usando solo la información técnica proporcionada.
    
    Contexto técnico: {contexto}
    Pregunta: {pregunta}
    Respuesta humana corta:"""
    
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "llama3.2:1b",
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.json()['response']
    except:
        return f"[FLORES IA - Modo Simulación]: Basándome en los documentos, puedo decirte que {cachos[0].lower()}."

def demo_rag_ia():
    print("--- Ejercicio 6: RAG + FLORES IA (De Cachos a Humano) ---")
    
    client = chromadb.Client()
    collection = client.create_collection(name="flores_ia_knowledge")
    
    datos = [
        "El servidor de Flores IA se encuentra en la planta 3.",
        "El mantenimiento del sistema se realiza los domingos a las 2 AM.",
        "Flores IA utiliza algoritmos de última generación para procesar lenguaje natural."
    ]
    
    collection.add(
        documents=datos,
        ids=[str(uuid.uuid4()) for _ in datos]
    )
    
    pregunta = "¿Cuándo se hace el mantenimiento?"
    print(f"Pregunta: {pregunta}")
    
    # 1. Recuperación (RAG)
    resultados = collection.query(query_texts=[pregunta], n_results=1)
    cachos_crudos = resultados['documents'][0]
    print(f"\nCacho crudo recuperado: {cachos_crudos[0]}")
    
    # 2. Generación (IA)
    print("\n--- Respuesta Final de FLORES IA ---")
    respuesta_humana = obtener_respuesta_ia(cachos_crudos, pregunta)
    print(respuesta_humana)

if __name__ == "__main__":
    demo_rag_ia()
