import { useEffect, useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Mic, Sparkles, ArrowRight } from 'lucide-react';
import { useChatStore } from '../../stores/useChatStore';
import { useVoice } from '../../hooks/useVoice';
import Particles from './Particles';
import AgentAvatars from './AgentAvatars';
import { toast } from 'sonner';

const LandingHero = () => {
    const { setShowHero, createSession } = useChatStore();
    const { isSupported, startRecording } = useVoice();
    const [micPermission, setMicPermission] = useState<PermissionState | null>(null);
    const hasRequestedPermission = useRef(false);

    // Request mic permission on mount
    useEffect(() => {
        if (!hasRequestedPermission.current && isSupported) {
            hasRequestedPermission.current = true;

            // Request permission
            navigator.mediaDevices.getUserMedia({ audio: true })
                .then(() => {
                    setMicPermission('granted');
                    toast.success('🎤 Microphone Ready!', {
                        description: 'Voice input is enabled',
                        duration: 2000,
                    });
                })
                .catch(() => {
                    setMicPermission('denied');
                    toast.error('Microphone Access Denied', {
                        description: 'You can still use text input',
                        duration: 3000,
                    });
                });
        }
    }, [isSupported]);

    const handleMicClick = () => {
        if (!isSupported) {
            toast.error('Voice input not supported in this browser');
            return;
        }

        if (micPermission === 'denied') {
            toast.error('Microphone permission is required for voice input');
            return;
        }

        // Create session and transition
        createSession('New Consultation');
        startRecording();

        // Transition to chat after a brief delay
        setTimeout(() => {
            setShowHero(false);
        }, 500);
    };

    const handleSkip = () => {
        createSession('New Consultation');
        setShowHero(false);
    };

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                transition={{ duration: 0.5 }}
                className="fixed inset-0 z-50 overflow-hidden"
            >
                {/* Animated Gradient Background */}
                <div className="absolute inset-0 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950">
                    {/* Animated Orbs */}
                    <motion.div
                        animate={{
                            scale: [1, 1.2, 1],
                            opacity: [0.3, 0.5, 0.3],
                        }}
                        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
                        className="absolute top-0 right-0 w-[600px] h-[600px] bg-primary-saffron/20 rounded-full blur-[150px]"
                    />
                    <motion.div
                        animate={{
                            scale: [1, 1.3, 1],
                            opacity: [0.2, 0.4, 0.2],
                        }}
                        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut", delay: 2 }}
                        className="absolute bottom-0 left-0 w-[500px] h-[500px] bg-primary-green/20 rounded-full blur-[150px]"
                    />
                    <motion.div
                        animate={{
                            scale: [1, 1.1, 1],
                            opacity: [0.15, 0.3, 0.15],
                        }}
                        transition={{ duration: 12, repeat: Infinity, ease: "easeInOut", delay: 4 }}
                        className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[700px] bg-primary-blue/20 rounded-full blur-[180px]"
                    />
                </div>

                {/* Particles */}
                <Particles />

                {/* Content */}
                <div className="relative z-10 h-full flex flex-col items-center justify-center px-4 text-center">
                    {/* Tagline */}
                    <motion.div
                        initial={{ y: 50, opacity: 0 }}
                        animate={{ y: 0, opacity: 1 }}
                        transition={{ duration: 0.8, ease: 'easeOut' }}
                        className="mb-12"
                    >
                        {/* Main Title - HUGE */}
                        <motion.h1
                            initial={{ scale: 0.8, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 1, delay: 0.2, type: "spring", stiffness: 100 }}
                            className="text-6xl md:text-8xl lg:text-9xl font-black mb-6 tracking-tighter leading-none"
                        >
                            <motion.span
                                animate={{
                                    backgroundPosition: ['0% 50%', '100% 50%', '0% 50%'],
                                }}
                                transition={{ duration: 5, repeat: Infinity, ease: "linear" }}
                                className="bg-gradient-to-r from-primary-saffron via-white via-primary-green to-primary-saffron bg-clip-text text-transparent bg-[length:200%_auto]"
                                style={{
                                    WebkitBackgroundClip: 'text',
                                    WebkitTextFillColor: 'transparent',
                                }}
                            >
                                Proactive
                            </motion.span>
                            <br />
                            <motion.span
                                animate={{
                                    backgroundPosition: ['100% 50%', '0% 50%', '100% 50%'],
                                }}
                                transition={{ duration: 5, repeat: Infinity, ease: "linear" }}
                                className="bg-gradient-to-r from-primary-green via-white via-primary-saffron to-primary-green bg-clip-text text-transparent bg-[length:200%_auto]"
                                style={{
                                    WebkitBackgroundClip: 'text',
                                    WebkitTextFillColor: 'transparent',
                                }}
                            >
                                Multi-Agent AI
                            </motion.span>
                        </motion.h1>

                        {/* Subtitle */}
                        <motion.p
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.6, duration: 0.6 }}
                            className="text-3xl md:text-4xl font-bold text-white mb-8"
                        >
                            for Every Indian Citizen
                        </motion.p>

                        {/* Features */}
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 0.9 }}
                            className="flex flex-wrap justify-center gap-6 text-xl md:text-2xl text-slate-300 font-medium"
                        >
                            <span className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-primary-saffron animate-pulse"></span>
                                Government Schemes
                            </span>
                            <span className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-primary-white animate-pulse" style={{ animationDelay: '0.3s' }}></span>
                                Legal Rights
                            </span>
                            <span className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-primary-green animate-pulse" style={{ animationDelay: '0.6s' }}></span>
                                Healthcare Benefits
                            </span>
                        </motion.div>
                    </motion.div>

                    {/* Agent Avatars */}
                    <motion.div
                        initial={{ y: 30, opacity: 0 }}
                        animate={{ y: 0, opacity: 1 }}
                        transition={{ delay: 1.2, duration: 0.6 }}
                        className="mb-16"
                    >
                        <AgentAvatars />
                    </motion.div>

                    {/* Giant Mic Button */}
                    <motion.div
                        initial={{ scale: 0, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        transition={{
                            type: 'spring',
                            stiffness: 200,
                            damping: 15,
                            delay: 1.5
                        }}
                        className="relative mb-12"
                    >
                        {/* Pulsing Rings */}
                        <motion.div
                            animate={{
                                scale: [1, 1.5, 1],
                                opacity: [0.5, 0, 0.5],
                            }}
                            transition={{ duration: 2, repeat: Infinity, ease: "easeOut" }}
                            className="absolute inset-0 rounded-full bg-gradient-to-r from-primary-saffron to-primary-green blur-xl"
                        />
                        <motion.div
                            animate={{
                                scale: [1, 1.8, 1],
                                opacity: [0.3, 0, 0.3],
                            }}
                            transition={{ duration: 2, repeat: Infinity, ease: "easeOut", delay: 0.5 }}
                            className="absolute inset-0 rounded-full bg-gradient-to-r from-primary-green to-primary-saffron blur-xl"
                        />

                        {/* Main Button */}
                        <motion.button
                            onClick={handleMicClick}
                            whileHover={{ scale: 1.1 }}
                            whileTap={{ scale: 0.95 }}
                            disabled={!isSupported || micPermission === 'denied'}
                            className="relative group"
                        >
                            <div className="relative w-48 h-48 md:w-64 md:h-64 rounded-full bg-gradient-to-br from-primary-saffron via-white to-primary-green p-2 shadow-2xl shadow-primary-saffron/50">
                                <div className="w-full h-full rounded-full bg-slate-900 flex flex-col items-center justify-center gap-4 transition-all group-hover:bg-slate-800">
                                    <Mic className="text-white" size={80} strokeWidth={2} />
                                    <span className="text-white text-2xl font-bold">
                                        Speak Now
                                    </span>
                                </div>
                            </div>
                        </motion.button>
                    </motion.div>

                    {/* Skip Link */}
                    <motion.button
                        onClick={handleSkip}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 1.8 }}
                        whileHover={{ scale: 1.05 }}
                        className="flex items-center gap-2 text-slate-400 hover:text-white text-xl font-medium transition-colors group"
                    >
                        or continue with text
                        <ArrowRight className="group-hover:translate-x-1 transition-transform" size={20} />
                    </motion.button>

                    {/* Bottom Sparkles */}
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 2 }}
                        className="absolute bottom-10 flex items-center gap-3 text-slate-500 text-sm"
                    >
                        <Sparkles size={16} className="animate-pulse" />
                        <span>Powered by Multi-Agent AI Orchestration</span>
                        <Sparkles size={16} className="animate-pulse" style={{ animationDelay: '0.5s' }} />
                    </motion.div>
                </div>
            </motion.div>
        </AnimatePresence>
    );
};

export default LandingHero;
