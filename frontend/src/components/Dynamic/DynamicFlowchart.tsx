import { motion } from 'framer-motion';
import { ArrowRight, CheckCircle, Circle } from 'lucide-react';

interface FlowStep {
    id: string;
    title: string;
    description?: string;
    status?: 'completed' | 'current' | 'pending';
    icon?: string;
}

interface DynamicFlowchartProps {
    data: {
        title: string;
        steps: FlowStep[];
    };
}

const DynamicFlowchart = ({ data }: DynamicFlowchartProps) => {
    return (
        <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="p-6 bg-slate-800/50 border border-white/10 rounded-xl backdrop-blur-xl my-4"
        >
            <h3 className="text-xl font-bold text-white mb-6">{data.title}</h3>

            <div className="space-y-4">
                {data.steps.map((step, index) => {
                    const isCompleted = step.status === 'completed';
                    const isCurrent = step.status === 'current';
                    const isPending = step.status === 'pending' || !step.status;

                    return (
                        <motion.div
                            key={step.id}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.1 }}
                            className="flex items-start gap-4"
                        >
                            {/* Step Indicator */}
                            <div className="flex flex-col items-center">
                                <motion.div
                                    animate={{
                                        scale: isCurrent ? [1, 1.2, 1] : 1,
                                        boxShadow: isCurrent
                                            ? ['0 0 0 0 rgba(255, 153, 51, 0.4)', '0 0 0 10px rgba(255, 153, 51, 0)', '0 0 0 0 rgba(255, 153, 51, 0)']
                                            : 'none',
                                    }}
                                    transition={{
                                        duration: 2,
                                        repeat: isCurrent ? Infinity : 0,
                                    }}
                                    className={`
                                        w-12 h-12 rounded-full flex items-center justify-center
                                        ${isCompleted ? 'bg-green-500/20 border-2 border-green-500' : ''}
                                        ${isCurrent ? 'bg-primary-saffron/20 border-2 border-primary-saffron' : ''}
                                        ${isPending ? 'bg-slate-700/50 border-2 border-slate-600' : ''}
                                    `}
                                >
                                    {isCompleted ? (
                                        <CheckCircle className="text-green-400" size={24} />
                                    ) : isCurrent ? (
                                        <Circle className="text-primary-saffron fill-primary-saffron" size={24} />
                                    ) : (
                                        <Circle className="text-slate-500" size={24} />
                                    )}
                                </motion.div>

                                {/* Connector Line */}
                                {index < data.steps.length - 1 && (
                                    <motion.div
                                        initial={{ scaleY: 0 }}
                                        animate={{ scaleY: 1 }}
                                        transition={{ delay: index * 0.1 + 0.3, duration: 0.3 }}
                                        className={`
                                            w-0.5 h-16 mt-2
                                            ${isCompleted ? 'bg-green-500' : 'bg-slate-700'}
                                        `}
                                    />
                                )}
                            </div>

                            {/* Step Content */}
                            <div className="flex-1 pb-8">
                                <h4 className={`
                                    text-lg font-bold mb-1
                                    ${isCompleted ? 'text-green-400' : ''}
                                    ${isCurrent ? 'text-primary-saffron' : ''}
                                    ${isPending ? 'text-slate-400' : ''}
                                `}>
                                    {step.title}
                                </h4>
                                {step.description && (
                                    <p className="text-slate-400 text-sm">{step.description}</p>
                                )}
                            </div>
                        </motion.div>
                    );
                })}
            </div>
        </motion.div>
    );
};

export default DynamicFlowchart;
