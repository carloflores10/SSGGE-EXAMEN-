import axios from 'axios';

const API_URL = 'http://localhost:5005/api/chat';

export const aiService = {
  async sendMessage(message, history, settings) {
    try {
      const response = await axios.post(API_URL, {
        message,
        history,
        settings: {
          turbo: settings.turboMode,
          secure: settings.secureRag,
          neural: settings.neuralLink
        }
      });
      return response.data;
    } catch (error) {
      console.error('Error in AIService:', error);
      // Fallback local si el backend falla
      return {
        role: 'assistant',
        content: "[MODO SEGURO] Reconnecting AI Core... No he podido contactar con el núcleo cuántico, pero estoy procesando tu solicitud localmente. ¿Podrías repetir tu comando?",
        status: 'warning'
      };
    }
  }
};
