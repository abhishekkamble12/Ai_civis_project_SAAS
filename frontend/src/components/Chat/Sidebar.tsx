import { useState, useRef, useEffect } from 'react';
import { useChatStore } from '../../stores/useChatStore';
import {
    Plus,
    MessageSquare,
    Languages,
    Mic,
    MicOff,
    History as HistoryIcon,
    PanelLeft,
    ChevronLeft,
    User
} from 'lucide-react';
import { cn } from '../../lib/utils';
import gsap from 'gsap';

const Sidebar = () => {
    const {
        sessions,
        activeSessionId,
        setActiveSession,
        createSession,
        language,
        setLanguage,
        isVoiceEnabled,
        toggleVoice
    } = useChatStore();

    const [isOpen, setIsOpen] = useState(true);
    const sidebarRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (sidebarRef.current) {
            gsap.to(sidebarRef.current, {
                width: isOpen ? 280 : 80,
                duration: 0.6,
                ease: 'expo.inOut'
            });
        }
    }, [isOpen]);

    const languages = [
        { code: 'en', name: 'English' },
        { code: 'hi', name: 'हिंदी' },
        { code: 'mr', name: 'मराठी' },
        { code: 'ta', name: 'தமிழ்' },
        { code: 'gu', name: 'ગુજરાતી' },
        { code: 'kn', name: 'ಕನ್ನಡ' },
        { code: 'te', name: 'తెలుగు' },
        { code: 'ml', name: 'മലയാളം' },
        { code: 'pa', name: 'ਪੰਜਾਬੀ' }
    ];

    return (
        <div
            ref={sidebarRef}
            className="glass-dark h-full relative z-50 flex flex-col transition-all duration-300 overflow-hidden"
        >
            {/* Header */}
            <div className="p-4 flex items-center justify-between">
                {isOpen && (
                    <span className="font-bold text-xl text-primary-saffron tracking-tight animate-in fade-in slide-in-from-left-4">
                        Techsprint
                    </span>
                )}
                <button
                    onClick={() => setIsOpen(!isOpen)}
                    className="p-2 hover:bg-white/10 rounded-lg transition-colors text-slate-400"
                >
                    {isOpen ? <ChevronLeft size={20} /> : <PanelLeft size={20} />}
                </button>
            </div>

            {/* New Chat Button */}
            <div className="px-4 mb-4">
                <button
                    onClick={() => createSession('New Consultation')}
                    className={cn(
                        "w-full flex items-center justify-center gap-2 p-3 bg-gradient-to-r from-primary-saffron to-amber-500 text-white rounded-xl font-medium shadow-lg hover:shadow-primary-saffron/20 transition-all active:scale-95",
                        isOpen ? "px-4" : "px-0"
                    )}
                >
                    <Plus size={20} />
                    {isOpen && <span>New Session</span>}
                </button>
            </div>

            {/* Session History */}
            <div className="flex-1 overflow-y-auto px-4 custom-scrollbar">
                {isOpen && <p className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-4 flex items-center gap-2">
                    <HistoryIcon size={14} /> History
                </p>}
                <div className="space-y-2">
                    {sessions.map((session) => (
                        <button
                            key={session.id}
                            onClick={() => setActiveSession(session.id)}
                            className={cn(
                                "w-full flex items-center gap-3 p-3 rounded-xl transition-all group",
                                activeSessionId === session.id
                                    ? "bg-white/10 text-white border border-white/10"
                                    : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
                            )}
                        >
                            <MessageSquare size={18} className={cn(activeSessionId === session.id ? "text-primary-saffron" : "group-hover:text-primary-saffron")} />
                            {isOpen && <span className="truncate text-sm font-medium">{session.title}</span>}
                        </button>
                    ))}
                </div>
            </div>

            {/* Footer Controls */}
            <div className="p-4 border-t border-white/5 space-y-4">
                {/* Language Selection */}
                <div className="relative group">
                    <button className={cn(
                        "w-full flex items-center gap-3 p-3 text-slate-400 hover:bg-white/5 rounded-xl transition-colors",
                        !isOpen && "justify-center"
                    )}>
                        <Languages size={20} />
                        {isOpen && <span className="flex-1 text-left text-sm">{languages.find(l => l.code === language)?.name}</span>}
                    </button>

                    <div className="absolute bottom-full left-0 w-full mb-2 bg-slate-900/90 backdrop-blur-xl border border-white/10 rounded-xl overflow-hidden hidden group-hover:block animate-in fade-in slide-in-from-bottom-2">
                        {languages.map((l) => (
                            <button
                                key={l.code}
                                onClick={() => setLanguage(l.code)}
                                className="w-full text-left px-4 py-2 text-sm text-slate-300 hover:bg-white/10 transition-colors"
                            >
                                {l.name}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Voice Toggle */}
                <button
                    onClick={toggleVoice}
                    className={cn(
                        "w-full flex items-center gap-3 p-3 rounded-xl transition-all",
                        !isOpen && "justify-center",
                        isVoiceEnabled ? "bg-teal-500/20 text-teal-400" : "text-slate-400 hover:bg-white/5"
                    )}
                >
                    {isVoiceEnabled ? <Mic size={20} /> : <MicOff size={20} />}
                    {isOpen && <span className="flex-1 text-left text-sm">{isVoiceEnabled ? 'Voice Active' : 'Voice Off'}</span>}
                </button>

                {/* Profile Placeholder */}
                <div className={cn(
                    "w-full flex items-center gap-3 p-3 text-slate-400 border border-transparent rounded-xl",
                    !isOpen && "justify-center"
                )}>
                    <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-slate-700 to-slate-800 flex items-center justify-center text-slate-100 border border-white/10">
                        <User size={16} />
                    </div>
                    {isOpen && <span className="text-sm font-medium">Citizen v1.0</span>}
                </div>
            </div>
        </div>
    );
};

export default Sidebar;
