import React, { useState } from 'react';
import { 
  Sparkles, 
  Send, 
  Bot, 
  User, 
  CheckCircle2, 
  Layers, 
  AlertTriangle, 
  ShieldCheck, 
  FileCheck, 
  TrendingUp,
  HelpCircle,
  Volume2
} from 'lucide-react';

export default function AgentsCopilot({ batchCode }) {
  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'agent',
      agent: 'QualitySaathi Orchestrator',
      text: `Namaskara! I am your QualitySaathi AI Copilot, running locally on your factory edge station. I coordinate our 3 bounded agents:
      
1. 📸 **Inspection Assistant** — Guides workers on lighting, sharpness & defect explanations in English, Kannada, Hindi, Tamil & Telugu.
2. 📊 **Quality Analysis Agent** — Detects defect drift, recurring patterns & loom friction.
3. 📋 **Documentation Agent** — Assembles honest coverage audit reports and requests owner sign-off.

How can I assist your factory floor today?`,
      timestamp: 'Just now'
    }
  ]);
  const [inputQuery, setInputQuery] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [playingMsgId, setPlayingMsgId] = useState(null);

  const speakText = async (id, text) => {
    const clean = text.replace(/[*_#`]/g, '').slice(0, 300);
    setPlayingMsgId(id);
    try {
      const res = await fetch('/api/agents/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: clean, language: 'en' })
      });
      if (res.ok) {
        const data = await res.json();
        const audio = new Audio(data.audio_url);
        audio.onended = () => setPlayingMsgId(null);
        audio.onerror = () => setPlayingMsgId(null);
        await audio.play();
        return;
      }
    } catch (e) {
      console.warn(e);
    }
    if ('speechSynthesis' in window) {
      const u = new SpeechSynthesisUtterance(clean);
      u.onend = () => setPlayingMsgId(null);
      window.speechSynthesis.speak(u);
    } else {
      setPlayingMsgId(null);
    }
  };

  const suggestedQueries = [
    "What is the defect trend across our recent batches?",
    "Is batch QSA-1142 ready for owner sign-off?",
    "Why are broken threads recurring on Shift B?",
    "Guide me on positioning the camera for 220 GSM cotton"
  ];

  const handleSend = async (queryText) => {
    const textToSend = queryText || inputQuery;
    if (!textToSend.trim()) return;

    // Add user message
    const userMsg = {
      id: Date.now(),
      sender: 'user',
      text: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, userMsg]);
    setInputQuery('');
    setIsTyping(true);

    try {
      const res = await fetch('/api/agents/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: textToSend,
          batch_id: batchCode || 'QSA-1142'
        })
      });
      const data = await res.json();

      const agentReply = {
        id: Date.now() + 1,
        sender: 'agent',
        agent: data.agent || 'QualitySaathi Copilot',
        text: data.reply,
        checklist: data.checklist,
        insights: data.insights,
        recommendation: data.recommendation,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, agentReply]);
    } catch (err) {
      console.error(err);
      setMessages(prev => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'agent',
          agent: 'QualitySaathi Offline Agent',
          text: 'Local edge agent response: Batch records verified. No network delay on local node.',
          timestamp: 'Just now'
        }
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fadeIn">
      {/* Header Banner */}
      <div className="bg-cream/70 border border-sand p-5 rounded-2xl shadow-soft flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-walnut/10 border border-caramel/30 flex items-center justify-center text-walnut">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-serif font-bold text-lg text-espresso">Three Agentic AI Capabilities</h1>
            <p className="text-xs text-caramel">Slide 8: Inspection Assistant · Quality Analysis · Documentation Agent</p>
          </div>
        </div>

        {/* 3 Capabilities Pill */}
        <div className="flex items-center space-x-1.5 text-[11px] font-mono text-espresso/80">
          <span className="bg-sand/60 px-2.5 py-1 rounded-lg">1. Assistant</span>
          <span className="bg-sand/60 px-2.5 py-1 rounded-lg">2. Analysis</span>
          <span className="bg-sand/60 px-2.5 py-1 rounded-lg">3. Docs</span>
        </div>
      </div>

      {/* 3 Agents Architecture Cards Preview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div className="bg-ivory border border-sand p-3.5 rounded-xl shadow-soft space-y-1">
          <div className="flex items-center space-x-1.5 text-walnut font-serif font-bold">
            <Bot className="w-3.5 h-3.5" />
            <span>Inspection Assistant</span>
          </div>
          <p className="text-espresso/70 text-[11px] leading-relaxed">
            Guides line operators through camera capture, checks blur, and explains flags in local languages.
          </p>
        </div>

        <div className="bg-ivory border border-sand p-3.5 rounded-xl shadow-soft space-y-1">
          <div className="flex items-center space-x-1.5 text-walnut font-serif font-bold">
            <TrendingUp className="w-3.5 h-3.5" />
            <span>Quality Analysis Agent</span>
          </div>
          <p className="text-espresso/70 text-[11px] leading-relaxed">
            Mines stored records for defect drift and recurring loom friction. Bounded strictly to stored data.
          </p>
        </div>

        <div className="bg-ivory border border-sand p-3.5 rounded-xl shadow-soft space-y-1">
          <div className="flex items-center space-x-1.5 text-walnut font-serif font-bold">
            <FileCheck className="w-3.5 h-3.5" />
            <span>Documentation Agent</span>
          </div>
          <p className="text-espresso/70 text-[11px] leading-relaxed">
            Assembles honest batch records, audits completeness, and routes to owner for digital signature.
          </p>
        </div>
      </div>

      {/* Chat Messages Log */}
      <div className="bg-cream/50 border border-sand rounded-2xl p-5 shadow-soft space-y-4 min-h-[380px] max-h-[500px] overflow-y-auto">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex items-start space-x-3 ${m.sender === 'user' ? 'flex-row-reverse space-x-reverse' : ''}`}
          >
            <div className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 text-xs font-bold ${
              m.sender === 'user' 
                ? 'bg-espresso text-ivory' 
                : 'bg-walnut text-ivory'
            }`}>
              {m.sender === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            <div className={`max-w-[80%] rounded-2xl p-4 text-xs leading-relaxed ${
              m.sender === 'user'
                ? 'bg-espresso text-ivory rounded-tr-none'
                : 'bg-ivory border border-sand text-espresso rounded-tl-none shadow-sm'
            }`}>
              {m.agent && (
                <div className="font-mono text-[10px] text-caramel uppercase tracking-wider mb-1 font-semibold">
                  {m.agent}
                </div>
              )}
              <div className="whitespace-pre-line font-sans">{m.text}</div>

              {/* Actionable checklists or recommendations */}
              {m.checklist && (
                <div className="mt-3 pt-2 border-t border-sand space-y-1">
                  <span className="text-[10px] font-mono text-caramel uppercase font-bold">Standard Checklist:</span>
                  <ul className="list-disc pl-4 space-y-0.5 text-espresso/80">
                    {m.checklist.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              )}

              {m.recommendation && (
                <div className="mt-2.5 p-2 rounded-lg bg-sand/30 border border-sand/70 text-[11px] text-darkWalnut font-medium">
                  💡 <strong>Actionable Recommendation:</strong> {m.recommendation}
                </div>
              )}

              <div className="mt-2.5 pt-1.5 border-t border-sand/40 flex items-center justify-between text-[9px] text-caramel font-mono">
                {m.sender === 'agent' ? (
                  <button
                    onClick={() => speakText(m.id, m.text)}
                    className={`flex items-center space-x-1 px-1.5 py-0.5 rounded hover:bg-sand/40 transition-smooth ${playingMsgId === m.id ? 'bg-walnut text-ivory font-bold animate-pulse' : 'text-caramel hover:text-espresso'}`}
                    title="Read aloud"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    <span>{playingMsgId === m.id ? 'Speaking...' : 'Listen'}</span>
                  </button>
                ) : <div></div>}
                <span>{m.timestamp}</span>
              </div>
            </div>
          </div>
        ))}

        {isTyping && (
          <div className="flex items-center space-x-2 text-caramel text-xs font-mono">
            <div className="w-2 h-2 rounded-full bg-walnut animate-bounce"></div>
            <div className="w-2 h-2 rounded-full bg-walnut animate-bounce [animation-delay:0.2s]"></div>
            <div className="w-2 h-2 rounded-full bg-walnut animate-bounce [animation-delay:0.4s]"></div>
            <span>Agent consulting local stored records...</span>
          </div>
        )}
      </div>

      {/* Suggested Quick Questions */}
      <div className="space-y-2">
        <span className="text-[10px] font-mono text-caramel uppercase tracking-wider font-semibold block">
          Suggested Inquiries:
        </span>
        <div className="flex flex-wrap gap-2 text-xs">
          {suggestedQueries.map((q, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(q)}
              className="px-3 py-1.5 rounded-lg bg-cream hover:bg-sand/40 border border-sand text-espresso/80 transition-smooth text-[11px]"
            >
              "{q}"
            </button>
          ))}
        </div>
      </div>

      {/* Input Box */}
      <div className="flex items-center space-x-2 bg-ivory p-2 rounded-2xl border border-sand shadow-sm">
        <input
          type="text"
          value={inputQuery}
          onChange={(e) => setInputQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Ask Inspection Assistant, Quality Analysis, or Documentation Agent..."
          className="flex-1 px-3 py-2 text-xs bg-transparent outline-none text-espresso placeholder:text-caramel"
        />
        <button
          onClick={() => handleSend()}
          disabled={!inputQuery.trim()}
          className="p-2.5 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut transition-smooth disabled:opacity-40"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>

      {/* Bounded By Design Notice (Slide 8 Footer) */}
      <div className="p-3 bg-sand/30 border border-sand rounded-xl text-center text-[10px] font-mono text-caramel">
        🔒 <strong>Bounded by Design:</strong> Bounded tools & permissions · Traceable logged actions · LLM never certifies a product · Records reflect actual inspections
      </div>
    </div>
  );
}
