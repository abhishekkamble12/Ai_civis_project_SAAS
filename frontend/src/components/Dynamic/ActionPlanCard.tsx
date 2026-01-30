import { motion } from 'framer-motion';
import { Target, CheckCircle2, Circle, Clock, ArrowRight } from 'lucide-react';

interface ActionItem {
    id: string;
    text: string;
    status: 'pending' | 'in_progress' | 'complete';
    priority?: 'high' | 'medium' | 'low';
}

interface ActionPlanCardProps {
    data: {
        title: string;
        subtitle?: string;
        strategy?: string;
        items: ActionItem[];
        progress?: number;
        deadline?: string;
    };
}

const priorityColors = {
    high: '#EF4444',
    medium: '#F59E0B',
    low: '#22C55E',
};

const ActionPlanCard = ({ data }: ActionPlanCardProps) => {
    const completedCount = data.items.filter((item) => item.status === 'complete').length;
    const progress = data.progress ?? Math.round((completedCount / data.items.length) * 100);

    return (
        <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="p-6 bg-slate-900/80 border border-white/10 rounded-2xl backdrop-blur-xl my-4 relative overflow-hidden"
        >
            {/* Ambient Glow */}
            <motion.div
                animate={{ opacity: [0.2, 0.4, 0.2] }}
                transition={{ duration: 3, repeat: Infinity }}
                className="absolute top-0 right-0 w-40 h-40 bg-primary-saffron/20 rounded-full blur-3xl"
            />

            <div className="relative z-10">
                {/* Header */}
                <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                        <motion.div
                            animate={{ rotate: [0, 10, -10, 0] }}
                            transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
                            className="p-2.5 rounded-xl bg-primary-saffron/20 border border-primary-saffron/30"
                        >
                            <Target size={24} className="text-primary-saffron" />
                        </motion.div>
                        <div>
                            <h3 className="text-xl font-bold text-white">{data.title}</h3>
                            {data.subtitle && (
                                <p className="text-sm text-slate-400">{data.subtitle}</p>
                            )}
                        </div>
                    </div>

                    {data.deadline && (
                        <div className="flex items-center gap-1.5 text-xs text-slate-400 bg-slate-800/50 px-2.5 py-1.5 rounded-lg">
                            <Clock size={12} />
                            {data.deadline}
                        </div>
                    )}
                </div>

                {/* Strategy Highlight */}
                {data.strategy && (
                    <motion.div
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: 0.2 }}
                        className="mb-5 p-4 bg-primary-saffron/10 border border-primary-saffron/20 rounded-xl"
                    >
                        <p className="text-sm font-medium text-primary-saffron flex items-center gap-2">
                            <ArrowRight size={14} />
                            <span className="text-white">{data.strategy}</span>
                        </p>
                    </motion.div>
                )}

                {/* Progress Bar */}
                <div className="mb-5">
                    <div className="flex justify-between items-center mb-2">
                        <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Progress</span>
                        <span className="text-sm font-bold text-white">{progress}%</span>
                    </div>
                    <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                        <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${progress}%` }}
                            transition={{ duration: 1, delay: 0.3, ease: 'easeOut' }}
                            className="h-full bg-gradient-to-r from-primary-saffron to-primary-green rounded-full"
                            style={{
                                boxShadow: '0 0 10px rgba(255, 153, 51, 0.5)',
                            }}
                        />
                    </div>
                </div>

                {/* Action Items */}
                <div className="space-y-2">
                    {data.items.map((item, idx) => (
                        <motion.div
                            key={item.id}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.4 + idx * 0.1 }}
                            className={`flex items-center gap-3 p-3 rounded-lg border transition-all ${item.status === 'complete'
                                    ? 'bg-green-500/10 border-green-500/30'
                                    : item.status === 'in_progress'
                                        ? 'bg-primary-saffron/10 border-primary-saffron/30'
                                        : 'bg-slate-800/50 border-white/5 hover:border-white/10'
                                }`}
                        >
                            {item.status === 'complete' ? (
                                <CheckCircle2 size={18} className="text-green-400 shrink-0" />
                            ) : item.status === 'in_progress' ? (
                                <motion.div
                                    animate={{ rotate: 360 }}
                                    transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
                                >
                                    <Circle size={18} className="text-primary-saffron shrink-0" />
                                </motion.div>
                            ) : (
                                <Circle size={18} className="text-slate-500 shrink-0" />
                            )}

                            <span
                                className={`flex-1 text-sm ${item.status === 'complete' ? 'text-slate-400 line-through' : 'text-white'
                                    }`}
                            >
                                {item.text}
                            </span>

                            {item.priority && (
                                <span
                                    className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full"
                                    style={{
                                        backgroundColor: `${priorityColors[item.priority]}20`,
                                        color: priorityColors[item.priority],
                                    }}
                                >
                                    {item.priority}
                                </span>
                            )}
                        </motion.div>
                    ))}
                </div>
            </div>
        </motion.div>
    );
};

export default ActionPlanCard;
