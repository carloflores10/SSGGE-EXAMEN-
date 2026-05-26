import React, { createContext, useContext, useState, useCallback, useMemo } from 'react';

const AIContext = createContext();

export const THEMES = {
  blue: { name: "Azul Neon", primary: "#007bff", secondary: "#8a2be2", cyan: "#00ffff", background: "#050816", glow: "rgba(0, 123, 255, 0.5)" },
  purple: { name: "Cyber Purple", primary: "#ff00ff", secondary: "#8a2be2", cyan: "#ff00ff", background: "#0a0510", glow: "rgba(255, 0, 255, 0.5)" },
  matrix: { name: "Matrix Green", primary: "#00ff41", secondary: "#003b00", cyan: "#00ff41", background: "#000500", glow: "rgba(0, 255, 65, 0.5)" },
  energy: { name: "Red Energy", primary: "#ff0000", secondary: "#550000", cyan: "#ff4400", background: "#080000", glow: "rgba(255, 0, 0, 0.5)" },
  vision: { name: "Vision White", primary: "#ffffff", secondary: "#aaaaaa", cyan: "#00ffff", background: "#0a0a0a", glow: "rgba(255, 255, 255, 0.3)" }
};

export const AIProvider = ({ children }) => {
  const [currentTheme, setCurrentTheme] = useState(THEMES.blue);
  const [neuralLink, setNeuralLink] = useState(true);
  const [secureRag, setSecureRag] = useState(true);
  const [turboMode, setTurboMode] = useState(false);
  const [voiceMode, setVoiceMode] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [isMuted, setIsMuted] = useState(true);
  const [activeApp, setActiveApp] = useState('chat');
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Iniciando Flores IA 3D... Protocolos de seguridad activos. ¿Cómo puedo ayudarte hoy?' }
  ]);

  const toggleTheme = (themeKey) => {
    if (THEMES[themeKey]) setCurrentTheme(THEMES[themeKey]);
  };

  const addMessage = useCallback((msg) => {
    setMessages(prev => [...prev.slice(-15), msg]); // Mantener historial de 15 mensajes
  }, []);

  const value = useMemo(() => ({
    currentTheme, toggleTheme,
    neuralLink, setNeuralLink,
    secureRag, setSecureRag,
    turboMode, setTurboMode,
    voiceMode, setVoiceMode,
    demoMode, setDemoMode,
    isMuted, setIsMuted,
    activeApp, setActiveApp,
    messages, addMessage
  }), [currentTheme, neuralLink, secureRag, turboMode, voiceMode, demoMode, isMuted, activeApp, messages, addMessage]);

  return <AIContext.Provider value={value}>{children}</AIContext.Provider>;
};

export const useAI = () => {
  const context = useContext(AIContext);
  if (!context) throw new Error('useAI must be used within an AIProvider');
  return context;
};
