import json
import sys
import unicodedata

class MiniSaaS:
    """Simulación de un SaaS que gestiona un inventario de productos."""
    def __init__(self):
        self.productos = {
            "laptop": {"precio": 1200, "stock": 5},
            "raton": {"precio": 25, "stock": 50},
            "teclado": {"precio": 45, "stock": 20}
        }

    def consultar_producto(self, nombre):
        producto = self.productos.get(nombre.lower())
        if producto:
            return {"status": "success", "data": producto}
        return {"status": "error", "message": "Producto no encontrado"}

INTRO = (
    "En este ejercicio lo importante es enseñar algo muy real: que una IA no solo “habla”, "
    "sino que puede conectarse a una aplicación y trabajar con datos como si fuera un asistente "
    "dentro de un sistema de empresa. Yo pregunto en lenguaje normal, la IA lo convierte en una "
    "petición entendible por el sistema, el MiniSaaS devuelve información, y la IA me lo explica "
    "otra vez en español claro.\n"
)


def _norm(s: str) -> str:
    s = s.strip().lower()
    s = "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )
    for ch in ["¿", "?", "!", "¡", ",", ".", ";", ":"]:
        s = s.replace(ch, " ")
    while "  " in s:
        s = s.replace("  ", " ")
    return s


def _build_help_message() -> str:
    return (
        "Ahora mismo este MiniSaaS entiende preguntas sobre inventario. "
        "Prueba con: “precio del laptop”, “stock del teclado”, “cuanto cuesta el raton”. "
        "Productos disponibles: laptop, raton, teclado."
    )


def ia_transformar_peticion(pregunta_humana):
    q = _norm(pregunta_humana)
    palabras = q.split()

    if not palabras:
        return {"action": "smalltalk", "message": _build_help_message()}

    if any(p in palabras for p in ["hola", "buenas", "hey", "saludos"]):
        return {"action": "smalltalk", "message": "¡Hola! " + _build_help_message()}

    if ("porque" in palabras) or ("por" in palabras and "que" in palabras):
        return {
            "action": "smalltalk",
            "message": (
                "Porque este ejemplo está pensado para demostrar MCP con una app concreta: "
                "solo convierte preguntas relacionadas con productos del inventario. "
                + _build_help_message()
            ),
        }

    if any(p in palabras for p in ["ayuda", "help", "comandos", "menu"]):
        return {"action": "smalltalk", "message": _build_help_message()}

    synonyms = {
        "laptop": "laptop",
        "portatil": "laptop",
        "ordenador": "laptop",
        "raton": "raton",
        "mouse": "raton",
        "teclado": "teclado",
        "keyboard": "teclado",
    }

    producto = None
    for w in palabras:
        if w in synonyms:
            producto = synonyms[w]
            break

    if not producto:
        return {"action": "smalltalk", "message": _build_help_message()}

    wants_price = any(w in palabras for w in ["precio", "cuesta", "vale", "coste"])
    wants_stock = any(w in palabras for w in ["stock", "unidades", "queda", "quedan", "cantidad"])

    if wants_price and not wants_stock:
        fields = ["precio"]
    elif wants_stock and not wants_price:
        fields = ["stock"]
    else:
        fields = ["precio", "stock"]

    return {
        "action": "consultar_producto",
        "params": {"nombre": producto},
        "fields": fields,
    }

def ia_interpretar_respuesta(data_json):
    if data_json["status"] == "success":
        info = data_json["data"]
        return f"Claro, el producto tiene un precio de {info['precio']}€ y nos quedan {info['stock']} unidades en stock."
    return "Lo siento, no he podido encontrar ese producto en nuestro catálogo."


def ejecutar_flujo(saas, pregunta):
    print(f"Usuario: {pregunta}")

    peticion = ia_transformar_peticion(pregunta)
    if not peticion:
        print("IA (Transformación): No he podido convertir tu pregunta en una petición válida.")
        return

    if peticion.get("action") == "smalltalk":
        print(f"IA: {peticion.get('message', '')}")
        return

    print("IA (Transformación → Petición):")
    print(json.dumps(peticion, ensure_ascii=False, indent=2))

    if peticion.get("action") == "consultar_producto":
        resultado_tecnico = saas.consultar_producto(peticion["params"]["nombre"])
    else:
        resultado_tecnico = {"status": "error", "message": "Acción no soportada"}

    print("MiniSaaS (Respuesta técnica):")
    print(json.dumps(resultado_tecnico, ensure_ascii=False, indent=2))

    respuesta_final = ia_interpretar_respuesta(resultado_tecnico)
    print(f"IA (Interpretación final): {respuesta_final}")


if __name__ == "__main__":
    saas = MiniSaaS()
    
    print("--- Ejercicio 3: MCP - MiniSaaS (IA + App Connection) ---")
    print()
    print(INTRO)

    if "--interactive" in sys.argv:
        print("Modo interactivo: escribe una pregunta (Enter vacío para salir).")
        print("Ejemplos: “precio del laptop”, “stock del teclado”, “cuánto cuesta el raton”.")
        while True:
            try:
                pregunta = input("\nTu pregunta> ").strip()
            except EOFError:
                break
            if not pregunta:
                break
            print("\n" + "-" * 60)
            ejecutar_flujo(saas, pregunta)
        print("\nFin del modo interactivo.")
    else:
        pregunta = "¿Me puedes decir el precio y stock del Laptop?"
        ejecutar_flujo(saas, pregunta)
