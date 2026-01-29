import { motion } from 'framer-motion';
import { HeartPulse, Scale, BookOpen, Search } from 'lucide-react';

const agents = [
    { id: 'healthcare', icon: HeartPulse, color: 'text-teal-400', bgColor: 'bg-teal-500/10', name: 'Healthcare' },
    { id: 'legal', icon: Scale, color: 'text-amber-400', bgColor: 'bg-amber-500/10', name: 'Legal' },
    { id: 'procedure', icon: BookOpen, color: 'text-violet-400', bgColor: 'bg-violet-500/10', name: 'Procedure' },
    { id: 'rag', icon: Search, color: 'text-cyan-400', bgColor: 'bg-cyan-500/10', name: 'RAG Expert' },
];

const AgentAvatars = () => {
    return (
        <div className="flex gap-6 md:gap-12 items-center justify-center">
            {agents.map((agent, index) => {
                const Icon = agent.icon;
                return (
                    <motion.div
                        key={agent.id}
                        initial={{ y: 50, opacity: 0, scale: 0.8 }}
                        animate={{ y: 0, opacity: 1, scale: 1 }}
                        transition={{
                            delay: 0.3 + index * 0.1,
                            type: 'spring',
                            stiffness: 200,
                            damping: 15,
                        }}
                        whileHover={{ scale: 1.1, y: -10 }}
                        className="flex flex-col items-center gap-3"
                    >
                        <motion.div
                            animate={{
                                scale: [1, 1.05, 1],
                                boxShadow: [
                                    '0 0 20px rgba(0,0,0,0.3)',
                                    `0 0 40px ${agent.color.replace('text-', 'rgba(')}`,
                                    '0 0 20px rgba(0,0,0,0.3)',
                                ],
                            }}
                            transition={{
                                duration: 2,
                                repeat: Infinity,
                                ease: 'easeInOut',
                            }}
                            className={`
                                w-20 h-20 md:w-24 md:h-24 rounded-2xl
                                ${agent.bgColor}
                                border border-white/10
                                flex items-center justify-center
                                backdrop-blur-xl
                            `}
                        >
                            <Icon className={agent.color} size={40} />
                        </motion.div>
                        <motion.span
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 0.5 + index * 0.1 }}
                            className="text-sm md:text-base text-slate-300 font-medium"
                        >
                            {agent.name}
                        </motion.span>
                    </motion.div>
                );
            })}
        </div>
    );
};

export default AgentAvatars;
