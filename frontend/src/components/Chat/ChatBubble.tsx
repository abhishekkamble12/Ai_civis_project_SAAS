import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { Message } from '../../stores/useChatStore';
import { cn, formatDate } from '../../lib/utils';
import {
    HeartPulse,
    Scale,
    BookOpen,
    Search,
    Bot,
    User as UserIcon,
    Copy,
    Check,
    Volume2,
    VolumeX
} from 'lucide-react';
import { toast } from 'sonner';
import { useVoice } from '../../hooks/useVoice';
import { useChatStore } from '../../stores/useChatStore';
import gsap from 'gsap';

interface ChatBubbleProps {
    message: Message;
}

const ChatBubble = ({ message }: ChatBubbleProps) => {
    const isAssistant = message.role === 'assistant';
    const bubbleRef = useRef<HTMLDivElement>(null);
    const [copied, setCopied] = useState(false);
    const { speak, stopSpeaking, isSpeaking } = useVoice();
    const { isVoiceEnabled } = useChatStore();

    useEffect(() => {
        if (bubbleRef.current) {
            gsap.fromTo(bubbleRef.current,
                { scale: 0.8, opacity: 0, y: 20 },
                { scale: 1, opacity: 1, y: 0, duration: 0.5, ease: 'back.out(1.7)' }
            );
        }
    }, []);

    // Auto-speak assistant messages when voice is enabled
    useEffect(() => {
        if (isAssistant && isVoiceEnabled && message.content && !isSpeaking) {
            // Small delay to ensure the message is rendered
            const timer = setTimeout(() => {
                speak(message.content);
            }, 800);
            return () => clearTimeout(timer);
        }
    }, [isAssistant, isVoiceEnabled, message.content, speak, isSpeaking]);

    const getAgentTheme = (agent?: string) => {
        switch (agent?.toLowerCase()) {
            case 'healthcare': return { color: 'text-teal-400', bg: 'bg-teal-500/10', border: 'border-teal-500/20', icon: <HeartPulse className="text-teal-400" size={16} /> };
            case 'legal': return { color: 'text-amber-400', bg: 'bg-amber-500/10', border: 'border-amber-500/20', icon: <Scale className="text-amber-400" size={16} /> };
            case 'procedure': return { color: 'text-violet-400', bg: 'bg-violet-500/10', border: 'border-violet-500/20', icon: <BookOpen className="text-violet-400" size={16} /> };
            case 'rag_expert':
            case 'rag': return { color: 'text-cyan-400', bg: 'bg-cyan-500/10', border: 'border-cyan-500/20', icon: <Search className="text-cyan-400" size={16} /> };
            default: return { color: 'text-primary-saffron', bg: 'bg-primary-saffron/10', border: 'border-primary-saffron/20', icon: <Bot className="text-primary-saffron" size={16} /> };
        }
    };

    const theme = getAgentTheme(message.agent);

    const copyToClipboard = () => {
        navigator.clipboard.writeText(message.content);
        setCopied(true);
        toast.success('Copied to clipboard');
        setTimeout(() => setCopied(false), 2000);
    };

    const handleSpeak = () => {
        if (isSpeaking) {
            stopSpeaking();
        } else {
            speak(message.content);
        }
    };

    return (
        <div className={cn(
            "flex w-full mb-6 group transition-all",
            isAssistant ? "justify-start" : "justify-end"
        )}>
            <div
                ref={bubbleRef}
                className={cn(
                    "max-w-[85%] md:max-w-[70%] relative",
                    isAssistant ? "items-start" : "items-end"
                )}
            >
                {/* Header/Info */}
                <div className={cn(
                    "flex items-center gap-2 mb-2 px-1 text-[10px] uppercase tracking-widest font-bold",
                    isAssistant ? "text-slate-500" : "text-slate-500 flex-row-reverse"
                )}>
                    {isAssistant ? (
                        <>
                            {theme.icon}
                            <span className={theme.color}>{message.agent || 'Supervisor'}</span>
                        </>
                    ) : (
                        <>
                            <UserIcon size={12} />
                            <span>You</span>
                        </>
                    )}
                    <span className="opacity-50">•</span>
                    <span className="opacity-50">{formatDate(message.timestamp)}</span>
                </div>

                {/* Content Bubble */}
                <div className={cn(
                    "p-4 rounded-2xl transition-all relative overflow-hidden",
                    isAssistant
                        ? cn("bg-slate-900 border border-white/5", theme.border)
                        : "bg-gradient-to-br from-primary-blue to-indigo-900 text-white shadow-xl shadow-primary-blue/10"
                )}>
                    {/* Subtle Glow for AI */}
                    {isAssistant && <div className={cn("absolute inset-0 opacity-5", theme.bg)} />}

                    <div className="relative z-10 prose prose-invert prose-sm max-w-none">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {message.content}
                        </ReactMarkdown>
                    </div>

                    {/* Actions */}
                    {isAssistant && (
                        <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity flex gap-1">
                            <button
                                onClick={handleSpeak}
                                className={cn(
                                    "p-1.5 hover:bg-white/10 rounded-md transition-colors",
                                    isSpeaking
                                        ? "text-green-400"
                                        : "text-slate-400 hover:text-white"
                                )}
                                title={isSpeaking ? "Stop speaking" : "Read aloud"}
                            >
                                {isSpeaking ? <VolumeX size={14} /> : <Volume2 size={14} />}
                            </button>
                            <button
                                onClick={copyToClipboard}
                                className="p-1.5 hover:bg-white/10 rounded-md text-slate-400 hover:text-white transition-colors"
                                title="Copy message"
                            >
                                {copied ? <Check size={14} className="text-green-400" /> : <Copy size={14} />}
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default ChatBubble;
