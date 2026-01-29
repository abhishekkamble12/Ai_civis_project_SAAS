import { motion } from 'framer-motion';
import React from 'react';

interface CardItem {
    title: string;
    description?: string;
    icon?: React.ComponentType<{ size?: number; className?: string }>;
    color?: string;
    action?: {
        label: string;
        onClick: () => void;
    };
}

interface DynamicCardProps {
    data: {
        title: string;
        items: CardItem[];
        layout?: 'grid' | 'list';
    };
}

const DynamicCard = ({ data }: DynamicCardProps) => {
    const layout = data.layout || 'grid';

    return (
        <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="p-6 bg-slate-800/50 border border-white/10 rounded-xl backdrop-blur-xl my-4"
        >
            <h3 className="text-xl font-bold text-white mb-6">{data.title}</h3>

            <div className={layout === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 gap-4' : 'space-y-4'}>
                {data.items.map((item, index) => {
                    const Icon = item.icon;
                    return (
                        <motion.div
                            key={index}
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: index * 0.1 }}
                            whileHover={{ scale: 1.02, y: -2 }}
                            className="p-4 bg-slate-900/50 border border-white/5 rounded-lg hover:border-white/20 transition-all cursor-pointer"
                        >
                            {Icon && (
                                <div className="mb-3">
                                    <Icon size={24} className={item.color || 'text-primary-saffron'} />
                                </div>
                            )}
                            <h4 className="text-white font-bold mb-1">{item.title}</h4>
                            {item.description && (
                                <p className="text-slate-400 text-sm mb-3">{item.description}</p>
                            )}
                            {item.action && (
                                <button
                                    onClick={item.action.onClick}
                                    className="text-primary-saffron hover:text-primary-green text-sm font-medium transition-colors"
                                >
                                    {item.action.label} →
                                </button>
                            )}
                        </motion.div>
                    );
                })}
            </div>
        </motion.div>
    );
};

export default DynamicCard;
