import { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Sparkles } from 'lucide-react';
import { useChatStore } from '../stores/useChatStore';
import { getChatHistory } from '../lib/api';
import ChatBubble from '../components/Chat/ChatBubble';
import InputBar from '../components/Chat/InputBar';
import TopBar from '../components/Chat/TopBar';
import GodModeDashboard from '../components/GodMode/GodModeDashboard';

const Chat = () => {
    const { activeSessionId, messages, showGodMode, currentStreamingMessage, setMessages } = useChatStore();
    const currentMessages = activeSessionId ? messages[activeSessionId] || [] : [];
    const scrollRef = useRef<HTMLDivElement>(null);
    const bottomRef = useRef<HTMLDivElement>(null);
    const historyLoadedRef = useRef<Set<string>>(new Set());

    // Load conversation history when session changes
    useEffect(() => {
        const loadHistory = async () => {
            if (!activeSessionId) return;

            // Don't reload if already loaded
            if (historyLoadedRef.current.has(activeSessionId)) return;

            // Don't load if messages already exist (from localStorage)
            if (currentMessages.length > 0) {
                historyLoadedRef.current.add(activeSessionId);
                return;
            }

            try {
                const historyResponse = await getChatHistory(activeSessionId);

                if (historyResponse.messages.length > 0) {
                    // Convert history to Message format
                    const loadedMessages = historyResponse.messages.map((msg, idx) => ({
                        id: `history-${idx}-${Date.now()}`,
                        role: msg.role,
                        content: msg.content,
                        agent: msg.agent_name || undefined,
                        timestamp: new Date(msg.created_at).getTime(),
                    }));

                    // Set messages in store
                    setMessages(activeSessionId, loadedMessages);
                    historyLoadedRef.current.add(activeSessionId);

                    console.log(`Loaded ${loadedMessages.length} messages from history for session ${activeSessionId}`);
                }
            } catch (error) {
                console.error('Failed to load chat history:', error);
                // Don't block UI on history load failure
            }
        };

        loadHistory();
    }, [activeSessionId]);

    useEffect(() => {
        if (bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [currentMessages, currentStreamingMessage]);

    return (
        <div className="h-full flex relative w-full">
            {/* Main Chat Panel */}
            <div className={`h-full flex flex-col relative transition-all duration-300 ${showGodMode ? 'w-[70%]' : 'w-full'}`}>
                {/* Top Bar */}
                <TopBar />

                {/* Scrollable Chat Area */}
                <div
                    ref={scrollRef}
                    className="flex-1 overflow-y-auto px-4 md:px-8 pt-10 pb-40 custom-scrollbar"
                >
                    <div className="max-w-4xl mx-auto w-full">
                        {currentMessages.length === 0 ? (
                            <motion.div
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                className="flex flex-col items-center justify-center min-h-[60vh] text-center"
                            >
                                <motion.div
                                    animate={{
                                        scale: [1, 1.1, 1],
                                        boxShadow: [
                                            '0 0 20px rgba(255, 153, 51, 0.3)',
                                            '0 0 40px rgba(255, 153, 51, 0.5)',
                                            '0 0 20px rgba(255, 153, 51, 0.3)',
                                        ],
                                    }}
                                    transition={{
                                        duration: 2,
                                        repeat: Infinity,
                                        ease: 'easeInOut',
                                    }}
                                    className="w-20 h-20 mb-8 rounded-full bg-gradient-to-tr from-primary-saffron/20 to-primary-saffron/5 flex items-center justify-center border border-primary-saffron/20 shadow-2xl"
                                >
                                    <Sparkles className="text-primary-saffron" size={40} />
                                </motion.div>
                                <motion.h1
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    transition={{ delay: 0.2 }}
                                    className="text-4xl md:text-5xl font-black text-white mb-4 tracking-tighter"
                                >
                                    नमस्ते <span className="text-primary-saffron text-glow-saffron">Welcome</span>
                                </motion.h1>
                                <motion.p
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    transition={{ delay: 0.4 }}
                                    className="text-slate-400 text-lg max-w-lg mb-12 font-medium"
                                >
                                    Your AI-powered assistant for government schemes, legal aid, and procedural guides.
                                </motion.p>
                            </motion.div>
                        ) : (
                            <div className="flex flex-col">
                                <AnimatePresence>
                                    {currentMessages.map((msg, idx) => (
                                        <motion.div
                                            key={msg.id}
                                            initial={{ opacity: 0, y: 20 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: idx * 0.05 }}
                                        >
                                            <ChatBubble message={msg} />
                                        </motion.div>
                                    ))}
                                </AnimatePresence>

                                {/* Streaming Message */}
                                {currentStreamingMessage && (
                                    <motion.div
                                        initial={{ opacity: 0, y: 20 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        className="flex w-full mb-6 justify-start"
                                    >
                                        <div className="max-w-[85%] md:max-w-[70%] relative">
                                            <div className="p-4 rounded-2xl bg-slate-900 border border-white/5">
                                                <div className="prose prose-invert prose-sm max-w-none">
                                                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                        {currentStreamingMessage}
                                                    </ReactMarkdown>
                                                    <motion.span
                                                        animate={{ opacity: [1, 0.3, 1] }}
                                                        transition={{ duration: 1, repeat: Infinity }}
                                                        className="inline-block w-2 h-4 bg-primary-saffron ml-1"
                                                    />
                                                </div>
                                            </div>
                                        </div>
                                    </motion.div>
                                )}

                                <div ref={bottomRef} className="h-4" />
                            </div>
                        )}
                    </div>
                </div>

                {/* Input Area */}
                <InputBar />
            </div>

            {/* God Mode Sidebar */}
            {showGodMode && (
                <div className="w-[30%] h-full border-l border-white/10">
                    <GodModeDashboard />
                </div>
            )}
        </div>
    );
};

export default Chat;
