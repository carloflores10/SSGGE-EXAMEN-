import requests
import json

def chat_with_ollama(prompt, model="llama3.2:1b"):
    """
    Función para interactuar con la API local de Ollama.
    Usamos llama3.2:1b por ser ligero, rápido y eficiente para pruebas de examen.
    """
    url = "http://localhost:11434/api/generate"
    
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()['response']
    except requests.exceptions.ConnectionError:
        return "Error: Ollama no está en ejecución. Asegúrate de tener Ollama instalado y corriendo localmente."
    except Exception as e:
        return f"Error inesperado: {str(e)}"

if __name__ == "__main__":
    print("--- Ejercicio 1: Ollama Chat ---")
    pregunta = "¿Qué es un sistema de gestión empresarial?"
    print(f"Pregunta: {pregunta}")
    
    respuesta = chat_with_ollama(pregunta)
    print(f"\nRespuesta de Ollama:\n{respuesta}")
    
    print("\n--- Justificación del Modelo ---")
    print("Modelo utilizado: llama3.2:1b")
    print("- Potencia: Suficiente para tareas de razonamiento básico y procesamiento de texto.")
    print("- Rapidez: Al ser un modelo de 1.3B parámetros, la latencia es mínima (inferior a 1s en la mayoría de CPUs).")
    print("- Consumo de memoria: Requiere menos de 2GB de RAM, ideal para entornos de desarrollo y exámenes.")
    print("- Generación: Coherente y precisa para definiciones y asistencia técnica básica.")
