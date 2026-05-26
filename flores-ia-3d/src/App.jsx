import React, { useState, useRef, useEffect, useCallback } from 'react';
import { 
  Send, Bot, User, Mic, Cpu, Shield, Zap, Bell, Palette, Play, 
  Volume2, VolumeX, Activity, Terminal, Search, FileText, Code, 
  Command, Trash2, Plus, MicOff
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Canvas } from '@react-three/fiber';
import { Scene } from './scenes/Scene';
import { cn } from './utils';
import { useAI, THEMES } from './context/AIContext';
import { aiService } from './services/aiService';

// --- COMPONENTES UI MODULARES ---

const AppWindow = ({ title, children, icon: Icon }) => {
  const { currentTheme } = useAI();
  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      className="flex flex-col h-full w-full glass rounded-3xl border border-white/10 overflow-hidden shadow-2xl"
    >
      <div className="flex items-center justify-between px-6 py-4 border-b border-white/5 bg-white/5">
        <div className="flex items-center gap-3">
          <Icon size={18} style={{ color: currentTheme.cyan }} />
          <span className="text-xs font-black uppercase tracking-[0.3em] opacity-80">{title}</span>
        </div>
        <div className="flex gap-1.5">
          <div className="w-2.5 h-2.5 rounded-full bg-white/10" />
          <div className="w-2.5 h-2.5 rounded-full bg-white/10" />
          <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: currentTheme.primary }} />
        </div>
      </div>
      <div className="flex-grow overflow-y-auto p-6 custom-scrollbar">
        {children}
      </div>
    </motion.div>
  );
};

const App = () => {
  const { 
    currentTheme, toggleTheme, neuralLink, setNeuralLink, secureRag, setSecureRag,
    turboMode, setTurboMode, voiceMode, setVoiceMode, demoMode, setDemoMode,
    isMuted, setIsMuted, activeApp, setActiveApp, messages, addMessage 
  } = useAI();

  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [notification, setNotification] = useState(null);
  const chatEndRef = useRef(null);

  const notify = (msg) => {
    setNotification(msg);
    setTimeout(() => setNotification(null), 3000);
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isTyping) return;

    const userMsg = { role: 'user', content: input };
    addMessage(userMsg);
    setInput('');
    setIsTyping(true);

    // Lógica de Comandos Rápidos
    const cmd = input.toLowerCase().trim();
    if (cmd === 'activate turbo') { setTurboMode(true); notify("Turbo Mode Activated"); }
    if (cmd === 'enable neural') { setNeuralLink(true); notify("Neural Link Online"); }
    if (cmd === 'demo mode') { setDemoMode(!demoMode); notify("Demo Mode Toggled"); }

    // Llamada al servicio IA Real pasándole el historial completo del contexto
    const response = await aiService.sendMessage(input, messages, { turboMode, secureRag, neuralLink });
    addMessage(response);
    setIsTyping(false);
  };

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  return (
    <div className="flex h-screen w-screen text-white overflow-hidden relative" style={{ backgroundColor: currentTheme.background }}>
      <AnimatePresence>
        {notification && (
          <motion.div initial={{ x: 100, opacity: 0 }} animate={{ x: 0, opacity: 1 }} exit={{ x: 100, opacity: 0 }} className="fixed top-6 right-6 z-50 glass p-4 rounded-xl border-l-4 border-cyan flex items-center gap-3">
            <Bell size={16} className="text-cyan" />
            <span className="text-sm font-medium">{notification}</span>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="absolute inset-0 z-0">
        <Canvas camera={{ position: [0, 0, 5] }}>
          <Scene theme={currentTheme} isDemoMode={demoMode} />
        </Canvas>
      </div>

      {/* Sidebar Principal */}
      <div className="w-24 h-full glass border-r border-white/5 flex flex-col items-center py-10 gap-8 z-20">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-primary to-secondary flex items-center justify-center neo-shadow"><Bot size={24} /></div>
        <div className="flex flex-col gap-6">
          {[
            { id: 'chat', icon: Bot, label: 'Chat' },
            { id: 'search', icon: Search, label: 'Search' },
            { id: 'notes', icon: FileText, label: 'Notes' },
            { id: 'code', icon: Code, label: 'Code' },
            { id: 'monitor', icon: Activity, label: 'System' },
          ].map(app => (
            <button key={app.id} onClick={() => setActiveApp(app.id)} className={cn("p-4 rounded-2xl transition-all relative group", activeApp === app.id ? "glass text-cyan" : "text-white/30 hover:text-white")}>
              <app.icon size={22} />
              <div className="absolute left-full ml-4 px-3 py-1.5 glass rounded-lg text-[10px] uppercase font-black tracking-widest opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-50">{app.label}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Contenido Dinámico */}
      <main className="flex-grow flex p-8 gap-8 z-10 overflow-hidden">
        <div className="flex-grow max-w-5xl mx-auto flex flex-col h-full">
          <header className="flex justify-between items-center mb-10">
            <h1 className="text-3xl font-black italic tracking-tighter" style={{ color: currentTheme.primary }}>FLORES IA <span className="text-white/20 not-italic font-thin ml-2 text-sm tracking-[0.5em] uppercase">Core OS</span></h1>
            <div className="flex gap-4">
              <button onClick={() => setVoiceMode(!voiceMode)} className={cn("p-3 glass rounded-full transition-all", voiceMode ? "text-cyan" : "text-white/30")}>
                {voiceMode ? <Mic size={18} /> : <MicOff size={18} />}
              </button>
              <button onClick={() => setIsMuted(!isMuted)} className="p-3 glass rounded-full">{isMuted ? <VolumeX size={18} /> : <Volume2 size={18} />}</button>
            </div>
          </header>

          <div className="flex-grow overflow-hidden">
            {activeApp === 'chat' && (
              <AppWindow title="Neural Link Chat" icon={Bot}>
                <div className="flex flex-col h-full">
                  <div className="flex-grow space-y-6 mb-6 overflow-y-auto pr-2 custom-scrollbar">
                    {messages.map((msg, i) => (
                      <div key={i} className={cn("flex gap-4", msg.role === 'user' ? "flex-row-reverse" : "")}>
                        <div className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 shadow-lg" style={{ backgroundColor: msg.role === 'user' ? currentTheme.primary : currentTheme.secondary }}>
                          {msg.role === 'user' ? <User size={20} /> : <Bot size={20} />}
                        </div>
                        <div className={cn("p-4 rounded-2xl text-sm border", msg.role === 'user' ? "bg-white/5 border-white/10" : "glass border-white/5")}>{msg.content}</div>
                      </div>
                    ))}
                    {isTyping && <div className="flex gap-2 p-4 glass rounded-xl w-fit animate-pulse"><div className="w-2 h-2 bg-cyan rounded-full" /><div className="w-2 h-2 bg-cyan rounded-full delay-75" /><div className="w-2 h-2 bg-cyan rounded-full delay-150" /></div>}
                    <div ref={chatEndRef} />
                  </div>
                  <form onSubmit={handleSend} className="relative mt-auto">
                    <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Escribe un mensaje humano..." className="w-full glass p-4 pr-16 rounded-2xl outline-none border border-white/10" />
                    <button type="submit" className="absolute right-2 top-2 p-2.5 rounded-xl transition-all" style={{ backgroundColor: currentTheme.cyan, color: '#000' }}><Send size={18} /></button>
                  </form>
                </div>
              </AppWindow>
            )}
            {/* Otras apps se renderizan similarmente... */}
          </div>
        </div>

        {/* Panel Lateral de Control */}
        <div className="w-80 flex flex-col gap-6">
          <div className="glass p-8 rounded-3xl border border-white/5 flex flex-col gap-6">
            <h3 className="text-[10px] font-black uppercase tracking-[0.3em] opacity-40 flex items-center gap-2"><Command size={12} /> System Control</h3>
            <div className="space-y-3">
              {[
                { label: 'Neural Link', active: neuralLink, set: setNeuralLink, icon: Cpu },
                { label: 'Secure RAG', active: secureRag, set: setSecureRag, icon: Shield },
                { label: 'Turbo Mode', active: turboMode, set: setTurboMode, icon: Zap },
              ].map((mod, i) => (
                <div key={i} onClick={() => mod.set(!mod.active)} className="flex items-center justify-between p-4 glass rounded-2xl cursor-pointer hover:bg-white/5 transition-all">
                  <div className="flex items-center gap-3">
                    <mod.icon size={16} className={cn(mod.active ? "text-cyan" : "opacity-20")} />
                    <span className="text-xs font-medium">{mod.label}</span>
                  </div>
                  <div className={cn("w-2 h-2 rounded-full", mod.active ? "bg-green-500 shadow-[0_0_10px_#22c55e]" : "bg-red-500")} />
                </div>
              ))}
            </div>
          </div>

          <div className="glass p-8 rounded-3xl border border-white/5">
            <h3 className="text-[10px] font-black uppercase tracking-[0.3em] opacity-40 mb-6">Theme Laboratory</h3>
            <div className="grid grid-cols-5 gap-2">
              {Object.keys(THEMES).map(key => (
                <button key={key} onClick={() => toggleTheme(key)} className={cn("w-full aspect-square rounded-lg border-2 transition-all", currentTheme.name === THEMES[key].name ? "border-white scale-110" : "border-transparent")} style={{ backgroundColor: THEMES[key].primary }} />
              ))}
            </div>
          </div>

          <button onClick={() => setDemoMode(!demoMode)} className={cn("w-full py-5 rounded-3xl font-black uppercase tracking-[0.4em] text-xs transition-all", demoMode ? "bg-white text-black" : "glass border border-white/10 hover:bg-white/5")}>{demoMode ? "Stop Demo" : "Start Demo Presentation"}</button>
        </div>
      </main>

    </div>
  );
};

export default App;
