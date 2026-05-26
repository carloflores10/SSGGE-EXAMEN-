import subprocess
import os

def run_exercise(name, path):
    print(f"\n{'='*20} {name} {'='*20}")
    try:
        # Ejecutamos el script y capturamos la salida
        result = subprocess.run(["python3", path], capture_output=True, text=True, timeout=30)
        print(result.stdout)
        if result.stderr:
            print(f"Errores/Warnings:\n{result.stderr}")
        if result.returncode == 0:
            print(f"✅ {name}: EJECUTADO CORRECTAMENTE")
        else:
            print(f"❌ {name}: FALLÓ (Código de salida: {result.returncode})")
    except Exception as e:
        print(f"❌ Error al ejecutar {name}: {str(e)}")

if __name__ == "__main__":
    # Usamos rutas relativas al archivo test_all.py para evitar errores de ruta absoluta
    base_path = os.path.dirname(os.path.abspath(__file__))
    
    exercises = [
        ("Ejercicio 1: Ollama Chat", os.path.join(base_path, "ejercicio1_ollama/ollama_chat.py")),
        ("Ejercicio 2: Entrenamiento IA", os.path.join(base_path, "ejercicio2_entrenamiento/demo_entrenamiento.py")),
        ("Ejercicio 3: MCP - MiniSaaS", os.path.join(base_path, "ejercicio3_mcp/mini_saas_mcp.py")),
        ("Ejercicio 4: IA Agéntica", os.path.join(base_path, "ejercicio4_agente/ia_agentica.py")),
        ("Ejercicio 5: RAG - ChromaDB", os.path.join(base_path, "ejercicio5_rag/rag_chromadb_demo.py")),
    ]
    
    print("INICIANDO PRUEBA GENERAL DEL EXAMEN...")
    for name, path in exercises:
        run_exercise(name, path)
    print("\n" + "="*50)
    print("PRUEBA FINALIZADA")
