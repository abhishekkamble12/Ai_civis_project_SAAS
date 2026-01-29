import { useEffect, useRef } from 'react';
import { useChatStore } from '../stores/useChatStore';
import ChatBubble from '../components/Chat/ChatBubble';
import InputBar from '../components/Chat/InputBar';
import { Sparkles, ArrowDown, HelpCircle } from 'lucide-react';
import gsap from 'gsap';

const Chat = () => {
    const { activeSessionId, messages } = useChatStore();
    const currentMessages = activeSessionId ? messages[activeSessionId] || [] : [];
    const scrollRef = useRef<HTMLDivElement>(null);
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [currentMessages]);

    useEffect(() => {
        // Reveal text animation for empty state
        if (currentMessages.length === 0) {
            const tl = gsap.timeline();
            tl.fromTo('.welcome-title',
                { y: 30, opacity: 0 },
                { y: 0, opacity: 1, duration: 1, ease: 'expo.out' }
            )
                .fromTo('.welcome-card',
                    { y: 20, opacity: 0 },
                    { y: 0, opacity: 1, duration: 0.8, stagger: 0.1, ease: 'power2.out' },
                    '-=0.6'
                );
        }
    }, [currentMessages.length]);

    return (
        <div className="h-full flex flex-col relative w-full">
            {/* Scrollable Area */}
            <div
                ref={scrollRef}
                className="flex-1 overflow-y-auto px-4 md:px-8 pt-10 pb-40 custom-scrollbar"
            >
                <div className="max-w-4xl mx-auto w-full">
                    {currentMessages.length === 0 ? (
                        <div className="flex flex-col items-center justify-center min-h-[60vh] text-center">
                            <div className="w-20 h-20 mb-8 rounded-full bg-gradient-to-tr from-primary-saffron/20 to-primary-saffron/5 flex items-center justify-center border border-primary-saffron/20 shadow-2xl shadow-primary-saffron/5 animate-pulse">
                                <Sparkles className="text-primary-saffron" size={40} />
                            </div>
                            <h1 className="welcome-title text-4xl md:text-5xl font-black text-white mb-4 tracking-tighter">
                                नमस्ते <span className="text-primary-saffron text-glow-saffron text-3xl md:text-4xl block md:inline">Welcome to Techsprint</span>
                            </h1>
                            <p className="welcome-title text-slate-400 text-lg max-w-lg mb-12 font-medium">
                                Your AI-powered assistant for government schemes, legal aid, and procedural guides.
                            </p>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full">
                                {[
                                    { icon: <HelpCircle className="text-teal-400" />, title: "Healthcare Schemes", desc: "Check eligibility for PM-JAY and other health benefits." },
                                    { icon: <ArrowDown className="text-amber-400 rotate-[-45deg]" />, title: "Legal Rights", desc: "Understand your rights under labor law or rental agreements." },
                                    { icon: <ArrowDown className="text-violet-400" />, title: "Step-by-Step", desc: "Get clear instructions on applying for a PAN or Passport." },
                                    { icon: <Sparkles className="text-cyan-400" />, title: "Policy Search", desc: "Scan complex policy documents with our RAG system." }
                                ].map((card, i) => (
                                    <div key={i} className="welcome-card glass-dark p-6 rounded-2xl border border-white/5 hover:border-white/20 transition-all cursor-pointer group hover:bg-white/10">
                                        <div className="w-10 h-10 rounded-xl bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                                            {card.icon}
                                        </div>
                                        <h3 className="text-white font-bold mb-1">{card.title}</h3>
                                        <p className="text-slate-500 text-sm leading-relaxed">{card.desc}</p>
                                    </div>
                                ))}
                            </div>
                        </div>
                    ) : (
                        <div className="flex flex-col animate-in fade-in duration-1000">
                            {currentMessages.map((msg) => (
                                <ChatBubble key={msg.id} message={msg} />
                            ))}
                            <div ref={bottomRef} className="h-4" />
                        </div>
                    )}
                </div>
            </div>

            {/* Input Area */}
            <InputBar />
        </div>
    );
};

export default Chat;
