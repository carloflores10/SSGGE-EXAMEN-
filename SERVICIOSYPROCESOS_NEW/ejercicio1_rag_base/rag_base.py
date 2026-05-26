import chromadb
import uuid

def demo_rag_base():
    print("--- Ejercicio 1: RAG Base (ChromaDB + Chunks) ---")
    
    # Cliente efímero para la prueba de examen
    client = chromadb.Client()
    collection = client.create_collection(name="docs_servicios")
    
    # Grandes bloques de texto para simular documentación técnica
    texto_tecnico = """
    La arquitectura de microservicios permite desplegar aplicaciones de forma independiente.
    Las bases de datos vectoriales como ChromaDB son esenciales para el almacenamiento de embeddings.
    Un embedding es una representación numérica del significado semántico de un texto.
    El protocolo RAG combina la recuperación de documentos con la generación de lenguaje natural.
    Flores IA utiliza estos procesos para ofrecer respuestas precisas basadas en datos reales.
    """
    
    # División en cachos (chunks)
    chunks = [c.strip() for c in texto_tecnico.strip().split('\n')]
    
    print(f"Indexando {len(chunks)} cachos en la base vectorial...")
    
    # Insertar en ChromaDB
    collection.add(
        documents=chunks,
        ids=[str(uuid.uuid4()) for _ in chunks]
    )
    
    # Query semántica
    pregunta = "¿Qué es un embedding?"
    print(f"\nConsulta: {pregunta}")
    
    resultados = collection.query(query_texts=[pregunta], n_results=1)
    
    print("\n--- Resultado (Cacho Crudo recuperado) ---")
    print(f"Documento: {resultados['documents'][0][0]}")

if __name__ == "__main__":
    demo_rag_base()
