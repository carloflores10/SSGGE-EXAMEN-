import requests
import json
import os

def query_ia(prompt, system_prompt="Eres un asistente útil."):
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "llama3.2:1b",
        "prompt": f"System: {system_prompt}\nUser: {prompt}",
        "stream": False
    }
    try:
        response = requests.post(url, json=payload)
        return response.json()['response']
    except:
        return "Ollama no disponible (Simulación: La IA no conoce datos específicos sin entrenamiento)"

def demostrar_entrenamiento():
    print("--- Ejercicio 2: Entrenamiento (Fine-tuning conceptual via System Prompt) ---")
    
    pregunta = "¿Qué es el código azul en la oficina?"
    
    print("\n1. Respuesta ANTES del 'entrenamiento' (Sin contexto específico):")
    respuesta_pre = query_ia(pregunta)
    print(f"IA dice: {respuesta_pre}")
    
    # "Entrenamos" a la IA cargando los datos del JSON en su contexto (Few-shot / System Prompt)
    with open('datos_entrenamiento.json', 'r', encoding='utf-8') as f:
        datos = json.load(f)
    
    contexto_entrenamiento = "Eres un asistente de la empresa. Aquí tienes información específica que debes conocer:\n"
    for item in datos:
        contexto_entrenamiento += f"Pregunta: {item['prompt']} -> Respuesta: {item['completion']}\n"
    
    print("\n2. Respuesta DESPUÉS del 'entrenamiento' (Con contexto del JSON):")
    respuesta_post = query_ia(pregunta, system_prompt=contexto_entrenamiento)
    print(f"IA dice: {respuesta_post}")
    
    print("\nDiferencial detectado: La IA ahora responde con datos específicos que antes desconocía o inventaba.")

if __name__ == "__main__":
    # Asegurarse de estar en el directorio correcto para leer el JSON
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    demostrar_entrenamiento()
