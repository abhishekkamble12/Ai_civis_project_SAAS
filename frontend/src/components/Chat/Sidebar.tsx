import { motion } from 'framer-motion';
import { Plus, MessageSquare } from 'lucide-react';
import { useChatStore } from '../../stores/useChatStore';
import { cn } from '../../lib/utils';

const Sidebar = () => {
    const { sessions, activeSessionId, setActiveSession, createSession } = useChatStore();

    return (
        <motion.div
            initial={{ x: -300, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            transition={{ type: 'spring', stiffness: 200, damping: 25 }}
            className="w-64 h-full glass-premium border-r border-white/10 flex flex-col z-20"
        >
            {/* Header */}
            <div className="p-6 pb-2">
                <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => createSession('New Consultation')}
                    className="w-full flex items-center justify-center gap-2 px-4 py-3.5 bg-gradient-to-r from-primary-saffron to-orange-500 rounded-xl text-white font-bold shadow-lg shadow-primary-saffron/20 hover:shadow-primary-saffron/40 transition-all"
                >
                    <Plus size={20} strokeWidth={2.5} />
                    New Consultation
                </motion.button>
            </div>

            {/* Sessions List */}
            <div className="flex-1 overflow-y-auto custom-scrollbar p-2">
                <div className="space-y-1">
                    {sessions.map((session) => (
                        <motion.button
                            key={session.id}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            whileHover={{ x: 4 }}
                            onClick={() => setActiveSession(session.id)}
                            className={cn(
                                "w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition-all group",
                                activeSessionId === session.id
                                    ? "bg-primary-saffron/20 text-primary-saffron border border-primary-saffron/30"
                                    : "text-slate-300 hover:bg-slate-800/50 border border-transparent"
                            )}
                        >
                            <MessageSquare size={16} />
                            <span className="flex-1 text-sm font-medium truncate">{session.title}</span>
                        </motion.button>
                    ))}
                </div>
            </div>
        </motion.div>
    );
};

export default Sidebar;
