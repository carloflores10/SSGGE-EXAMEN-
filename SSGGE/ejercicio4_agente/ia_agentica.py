import time
import random

class AgenteIA:
    def __init__(self, mision):
        self.mision = mision
        self.estado = "Iniciando"
        self.pasos_completados = []

    def ejecutar_mision(self):
        print(f"--- Ejercicio 4: IA Agéntica ---")
        print(f"Misión encomendada: {self.mision}")
        
        acciones = [
            "Analizando requisitos del sistema...",
            "Escaneando vulnerabilidades de red...",
            "Optimizando base de datos de clientes...",
            "Generando informe de rendimiento final..."
        ]
        
        for accion in acciones:
            self.estado = "Trabajando"
            print(f"[{self.estado}] {accion}")
            # Simulación de esfuerzo autónomo
            time.sleep(1.5) 
            self.pasos_completados.append(accion)
            
            # Simulación de toma de decisiones independiente
            if random.random() > 0.8:
                print("[!] IA detectó un problema y lo corrigió de forma autónoma antes de seguir.")
        
        self.estado = "Misión Cumplida"
        print(f"\nResultado: {self.estado}")
        print(f"Resumen de acciones independientes: {len(self.pasos_completados)} pasos realizados sin intervención humana.")

if __name__ == "__main__":
    # La IA no es conversacional, le das una misión y ella trabaja sola
    agente = AgenteIA("Optimizar y asegurar el servidor de la empresa")
    agente.ejecutar_mision()
