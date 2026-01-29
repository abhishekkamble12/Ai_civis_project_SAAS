import { useEffect } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { useChatStore } from './stores/useChatStore';
import Chat from './pages/Chat';
import LandingHero from './components/Hero/LandingHero';
import Sidebar from './components/Chat/Sidebar';
import { Toaster } from 'sonner';
import { useDemo } from './hooks/useDemo';
import { useSoundEffects } from './hooks/useSoundEffects';

function App() {
    useDemo();
    useSoundEffects();
    const { showHero, activeSessionId, createSession } = useChatStore();

    useEffect(() => {
        // Create initial session if none exists and not showing hero
        if (!activeSessionId && !showHero) {
            createSession('New Consultation');
        }
    }, [activeSessionId, showHero, createSession]);

    return (
        <div className="h-screen w-full flex bg-background-indigo overflow-hidden selection:bg-primary-saffron/30 cosmic-gradient">
            <AnimatePresence mode="wait">
                {showHero ? (
                    // Hero with dramatic exit animation
                    <motion.div
                        key="hero"
                        initial={{ scale: 1, opacity: 1 }}
                        exit={{
                            scale: 0.8,
                            opacity: 0,
                            filter: 'blur(10px)',
                        }}
                        transition={{
                            duration: 0.6,
                            ease: [0.43, 0.13, 0.23, 0.96],
                        }}
                        className="absolute inset-0 z-50"
                    >
                        <LandingHero />
                    </motion.div>
                ) : (
                    // Chat interface with dramatic entrance
                    <motion.div
                        key="chat"
                        initial={{
                            scale: 1.2,
                            opacity: 0,
                            filter: 'blur(20px)',
                        }}
                        animate={{
                            scale: 1,
                            opacity: 1,
                            filter: 'blur(0px)',
                        }}
                        transition={{
                            duration: 0.7,
                            ease: [0.43, 0.13, 0.23, 0.96],
                            delay: 0.1,
                        }}
                        className="flex-1 flex relative bg-transparent overflow-hidden"
                    >
                        {/* Sidebar */}
                        <Sidebar />

                        {/* Main Chat Area */}
                        <main className="flex-1 relative bg-transparent overflow-hidden">
                            {/* Cosmic Background Elements */}
                            <div className="absolute inset-0 pointer-events-none overflow-hidden">
                                <motion.div
                                    initial={{ scale: 0, opacity: 0 }}
                                    animate={{ scale: 1, opacity: 1 }}
                                    transition={{ duration: 1.5, delay: 0.3 }}
                                    className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] rounded-full bg-primary-violet/20 blur-[120px] animate-pulse"
                                />
                                <motion.div
                                    initial={{ scale: 0, opacity: 0 }}
                                    animate={{ scale: 1, opacity: 1 }}
                                    transition={{ duration: 1.5, delay: 0.5 }}
                                    className="absolute bottom-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-primary-blue/20 blur-[120px] animate-pulse"
                                    style={{ animationDelay: '2s' }}
                                />
                            </div>

                            <Chat />
                        </main>
                    </motion.div>
                )}
            </AnimatePresence>
            <Toaster position="top-right" theme="dark" richColors />
        </div>
    );
}

export default App;

