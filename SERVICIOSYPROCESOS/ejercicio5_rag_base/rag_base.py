import chromadb
import uuid

# Simulación de un motor de embeddings sencillo (en la realidad usarías SentenceTransformers u Ollama)
def mock_embedding(text):
    # Genera un vector "dummy" basado en la longitud y caracteres para la prueba
    return [float(ord(c)) for c in text[:10].ljust(10, '0')]

def demo_rag_base():
    print("--- Ejercicio 5: RAG Base (ChromaDB + Chunks) ---")
    
    # 1. Inicializar cliente de ChromaDB (efímero para la prueba)
    client = chromadb.Client()
    
    # 2. Crear colección
    collection = client.create_collection(name="documentos_examen")
    
    # 3. Datos de ejemplo (Grandes bloques de texto divididos en cachos)
    texto_largo = """
    La inteligencia artificial (IA) es la simulación de procesos de inteligencia humana por parte de máquinas.
    Los sistemas de IA funcionan mediante la ingestión de grandes cantidades de datos de entrenamiento etiquetados.
    El aprendizaje profundo es un tipo de aprendizaje automático que entrena a una computadora para que realice tareas.
    Los embeddings son representaciones numéricas de conceptos en un espacio de n-dimensiones.
    ChromaDB es una base de datos vectorial de código abierto diseñada para aplicaciones de IA.
    """
    
    chunks = [c.strip() for c in texto_largo.strip().split('\n')]
    
    print(f"Indexando {len(chunks)} cachos en ChromaDB...")
    
    # 4. Insertar cachos (En un caso real ChromaDB puede generar embeddings automáticamente)
    collection.add(
        documents=chunks,
        ids=[str(uuid.uuid4()) for _ in chunks]
    )
    
    # 5. Realizar Query Semántica
    pregunta = "¿Qué es ChromaDB?"
    print(f"\nPregunta del usuario: {pregunta}")
    
    resultados = collection.query(
        query_texts=[pregunta],
        n_results=2
    )
    
    print("\n--- Resultados de Similitud Semántica (Cachos Crudos) ---")
    for i, doc in enumerate(resultados['documents'][0]):
        distancia = resultados['distances'][0][i]
        print(f"Cacho {i+1} [Distancia: {distancia:.4f}]: {doc}")

if __name__ == "__main__":
    demo_rag_base()
