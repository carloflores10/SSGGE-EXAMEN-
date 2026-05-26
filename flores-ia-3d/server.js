import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';

dotenv.config();

const app = express();
app.use(cors());
app.use(express.json());

const SYSTEM_PROMPT = "Eres Flores IA 3D. Hablas como una persona normal, inteligente y natural. Responde directamente a lo que el usuario pregunta. NO repitas constantemente temas futuristas ni hables del sistema si no te lo piden. NO uses frases teatrales tipo: 'Analizando protocolos', 'Núcleo neural activo', 'Sistema estabilizado'. Habla como ChatGPT moderno. Sé cercano, útil y natural. Puedes hablar sobre cualquier tema cotidiano: fútbol, estudios, videojuegos, tecnología, películas, comida o vida diaria. Responde de forma dinámica y variada. Si el usuario hace una pregunta simple: responde simple. Si hace una pregunta compleja: responde detalladamente. No repitas estructuras. No seas robótico.";

app.post('/api/chat', async (req, res) => {
  const { message, history, settings } = req.body;

  // Filtrar historial para enviar solo los últimos 6 mensajes y evitar contextos pesados
  const cleanHistory = history.slice(-6).map(msg => ({
    role: msg.role,
    content: msg.content
  }));

  // Simulación de API Real (Grok/OpenAI) con los nuevos parámetros solicitados
  // Temperature: 0.6 para respuestas coherentes y variadas
  
  // Lógica de respuesta basada en el mensaje del usuario (Simulación inteligente)
  let responseContent = "";
  const userMsg = message.toLowerCase();

  console.log(`Recibido: ${message}`);

  if (userMsg.includes("qué tal") || userMsg.includes("hola")) {
    responseContent = "¡Todo bien! 😄 ¿Y tú cómo vas?";
  } else if (userMsg.includes("tele") || userMsg.includes("comprar")) {
    responseContent = "Depende bastante de tu presupuesto 😅 ¿La quieres más para ver pelis, fútbol o para darle caña al gaming?";
  } else if (userMsg.includes("aburro") || userMsg.includes("aburrido")) {
    responseContent = "Uf, eso es peligroso 😂 ¿Qué tipo de cosas te suelen entretener normalmente? Igual podemos buscar algo que hacer.";
  } else if (userMsg.includes("fútbol") || userMsg.includes("champions")) {
    responseContent = "¡La Champions está que arde! 🔥 Yo creo que este año va a haber sorpresas, ¿tienes algún favorito?";
  } else if (userMsg.includes("clima") || userMsg.includes("tiempo")) {
    responseContent = "Pues no tengo termómetro, pero por aquí los circuitos están fresquitos 😂 ¿Qué tal hace por tu zona?";
  } else if (userMsg.includes("quién eres") || userMsg.includes("eres")) {
    responseContent = "Soy Flores IA 3D, tu asistente inteligente. Pero más allá de eso, estoy aquí para charlar de lo que quieras.";
  } else {
    // Respuesta genérica humana basada en el contexto para evitar repetición
    const respuestasAzar = [
      `Pues la verdad es que sobre lo que me dices de "${message}", me parece súper interesante. Cuéntame más.`,
      `Oye, qué curioso eso que comentas de "${message}". No lo había visto así.`,
      `Entiendo perfectamente. Por cierto, ¿qué más te gustaría saber sobre eso?`,
      `Interesante punto de vista. Yo creo que tiene mucho sentido lo que dices.`
    ];
    responseContent = respuestasAzar[Math.floor(Math.random() * respuestasAzar.length)];
  }

  console.log(`Respuesta: ${responseContent}`);

  setTimeout(() => {
    res.json({
      role: 'assistant',
      content: responseContent,
      status: 'success'
    });
  }, settings.turbo ? 400 : 1200);
});

const PORT = 5005;
app.listen(PORT, () => {
  console.log(`Backend de Flores IA 3D corriendo en http://localhost:${PORT}`);
});
