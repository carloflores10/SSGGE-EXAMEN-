#[OPEN] Debug Session: flores-ia-not-working

## Síntoma
- "Flores IA 3D" reporta: "no funciona" (pendiente de concretar: ¿no abre? ¿pantalla en blanco? ¿error en consola? ¿no responde el chat? ¿micrófono?)

## Entorno (pendiente)
- OS: macOS
- Navegador: Chrome (objetivo)
- Backend: Flask en puerto 5012

## Hipótesis (falsables)
1. El servidor Flask no está arrancando o el puerto 5012 está ocupado, por eso no carga la web.
2. La página carga pero Three.js/JS falla por un error en tiempo de ejecución (por ejemplo, `event` no definido o `SpeechRecognition`), dejando pantalla en blanco.
3. El chat falla por error de red al endpoint `/ask` (CORS, 404, 500) o por timeout con Ollama, y parece que “no funciona”.
4. El modo voz falla por permisos de micrófono o por reinicios de `recognition.start()` (DOMException), bloqueando interacción.
5. El rendimiento cae o hay un error WebGL (context lost / GPU), impidiendo renderizar el canvas.

## Plan de evidencia
- Levantar un Debug Server para recoger logs del frontend y del backend.
- Añadir instrumentación mínima (sin cambiar lógica de negocio) para reportar:
  - errores JS (window.onerror / unhandledrejection)
  - eventos clave (DOMContentLoaded, init 3D, submit chat, respuesta /ask)
  - errores Flask (excepciones en /ask)

## Estado
- Próximo paso: instrumentación + reproducción del fallo para capturar evidencia.
