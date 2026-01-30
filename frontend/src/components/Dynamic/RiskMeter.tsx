import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { ShieldAlert, ShieldCheck, Shield } from 'lucide-react';

interface RiskMeterProps {
    data: {
        title?: string;
        level: 'critical' | 'high' | 'moderate' | 'low' | 'minimal';
        label?: string;
        description?: string;
    };
}

const riskConfig = {
    critical: { color: '#EF4444', rotation: 160, icon: ShieldAlert, gradient: 'from-red-600 to-red-400' },
    high: { color: '#F97316', rotation: 130, icon: ShieldAlert, gradient: 'from-orange-500 to-orange-400' },
    moderate: { color: '#EAB308', rotation: 90, icon: Shield, gradient: 'from-yellow-500 to-yellow-400' },
    low: { color: '#22C55E', rotation: 50, icon: ShieldCheck, gradient: 'from-green-500 to-green-400' },
    minimal: { color: '#14B8A6', rotation: 20, icon: ShieldCheck, gradient: 'from-teal-500 to-teal-400' },
};

const RiskMeter = ({ data }: RiskMeterProps) => {
    const [animatedRotation, setAnimatedRotation] = useState(0);
    const config = riskConfig[data.level] || riskConfig.moderate;
    const Icon = config.icon;

    useEffect(() => {
        // Animate needle from 0 to target
        const timer = setTimeout(() => {
            setAnimatedRotation(config.rotation);
        }, 100);
        return () => clearTimeout(timer);
    }, [config.rotation]);

    return (
        <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="p-6 bg-slate-900/80 border border-white/10 rounded-2xl backdrop-blur-xl my-4 overflow-hidden relative"
        >
            {/* Background Glow */}
            <motion.div
                animate={{ opacity: [0.3, 0.5, 0.3] }}
                transition={{ duration: 2, repeat: Infinity }}
                className={`absolute inset-0 bg-gradient-to-br ${config.gradient} opacity-10 blur-xl`}
            />

            <div className="relative z-10">
                {/* Header */}
                <div className="flex items-center gap-3 mb-6">
                    <div
                        className="p-2 rounded-lg"
                        style={{ backgroundColor: `${config.color}20` }}
                    >
                        <Icon size={24} style={{ color: config.color }} />
                    </div>
                    <div>
                        <h3 className="text-lg font-bold text-white">{data.title || 'Risk Assessment'}</h3>
                        {data.description && (
                            <p className="text-sm text-slate-400">{data.description}</p>
                        )}
                    </div>
                </div>

                {/* Gauge */}
                <div className="relative w-48 h-28 mx-auto mb-4">
                    {/* Arc Background */}
                    <svg viewBox="0 0 200 100" className="w-full h-full">
                        {/* Background Arc */}
                        <path
                            d="M 20 100 A 80 80 0 0 1 180 100"
                            fill="none"
                            stroke="#333"
                            strokeWidth="12"
                            strokeLinecap="round"
                        />
                        {/* Gradient Arc Segments */}
                        <defs>
                            <linearGradient id="gaugeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                                <stop offset="0%" stopColor="#14B8A6" />
                                <stop offset="25%" stopColor="#22C55E" />
                                <stop offset="50%" stopColor="#EAB308" />
                                <stop offset="75%" stopColor="#F97316" />
                                <stop offset="100%" stopColor="#EF4444" />
                            </linearGradient>
                        </defs>
                        <path
                            d="M 20 100 A 80 80 0 0 1 180 100"
                            fill="none"
                            stroke="url(#gaugeGradient)"
                            strokeWidth="8"
                            strokeLinecap="round"
                            opacity="0.3"
                        />
                    </svg>

                    {/* Needle */}
                    <motion.div
                        initial={{ rotate: 0 }}
                        animate={{ rotate: animatedRotation }}
                        transition={{ type: 'spring', stiffness: 60, damping: 15, delay: 0.3 }}
                        className="absolute bottom-0 left-1/2 origin-bottom"
                        style={{ width: 4, height: 70, marginLeft: -2 }}
                    >
                        <div
                            className="w-full h-full rounded-full shadow-lg"
                            style={{
                                background: `linear-gradient(to top, ${config.color}, #FFF)`,
                                boxShadow: `0 0 10px ${config.color}`,
                            }}
                        />
                    </motion.div>

                    {/* Center Circle */}
                    <div
                        className="absolute bottom-0 left-1/2 -translate-x-1/2 w-6 h-6 rounded-full border-2"
                        style={{ backgroundColor: '#1E293B', borderColor: config.color }}
                    />
                </div>

                {/* Label */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.5 }}
                    className="text-center"
                >
                    <span
                        className="text-2xl font-black uppercase tracking-wider"
                        style={{ color: config.color }}
                    >
                        {data.label || data.level}
                    </span>
                </motion.div>
            </div>
        </motion.div>
    );
};

export default RiskMeter;
