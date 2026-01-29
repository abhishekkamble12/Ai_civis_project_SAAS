import { motion } from 'framer-motion';
import { Sparkles, Brain, Languages, Volume2, VolumeX } from 'lucide-react';
import { useChatStore } from '../../stores/useChatStore';
import { useVoice } from '../../hooks/useVoice';
import { cn } from '../../lib/utils';

const languages = [
    { code: 'en', name: 'English', flag: '🇬🇧' },
    { code: 'hi', name: 'Hindi', flag: '🇮🇳' },
    { code: 'mr', name: 'Marathi', flag: '🇮🇳' },
    { code: 'ta', name: 'Tamil', flag: '🇮🇳' },
    { code: 'gu', name: 'Gujarati', flag: '🇮🇳' },
    { code: 'kn', name: 'Kannada', flag: '🇮🇳' },
    { code: 'te', name: 'Telugu', flag: '🇮🇳' },
    { code: 'ml', name: 'Malayalam', flag: '🇮🇳' },
    { code: 'pa', name: 'Punjabi', flag: '🇮🇳' },
];

const TopBar = () => {
    const { showGodMode, toggleGodMode, language, setLanguage, isVoiceEnabled, toggleVoice } = useChatStore();
    const { isSupported: isVoiceSupported } = useVoice();
    const currentLang = languages.find(l => l.code === language) || languages[0];

    return (
        <div className="h-16 border-b border-white/10 bg-slate-900/50 backdrop-blur-xl flex items-center justify-between px-6 z-10">
            <div className="flex items-center gap-3">
                <Sparkles className="text-primary-saffron" size={24} />
                <h1 className="text-xl font-bold text-white">Techsprint</h1>
            </div>

            <div className="flex items-center gap-3">
                {/* Language Selector */}
                <div className="relative group">
                    <motion.button
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        className="flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800/50 hover:bg-slate-800 border border-white/10 hover:border-white/20 transition-all"
                    >
                        <span className="text-xl">{currentLang.flag}</span>
                        <span className="text-sm text-slate-300 font-medium">{currentLang.code.toUpperCase()}</span>
                        <Languages size={16} className="text-slate-400" />
                    </motion.button>

                    {/* Dropdown */}
                    <div className="absolute right-0 top-full mt-2 w-48 bg-slate-900 border border-white/10 rounded-lg shadow-xl opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
                        <div className="p-2 space-y-1">
                            {languages.map((lang) => (
                                <motion.button
                                    key={lang.code}
                                    whileHover={{ x: 4 }}
                                    onClick={() => setLanguage(lang.code)}
                                    className={cn(
                                        "w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition-colors",
                                        language === lang.code
                                            ? "bg-primary-saffron/20 text-primary-saffron"
                                            : "text-slate-300 hover:bg-slate-800"
                                    )}
                                >
                                    <span className="text-lg">{lang.flag}</span>
                                    <span className="text-sm font-medium">{lang.name}</span>
                                </motion.button>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Voice Toggle */}
                {isVoiceSupported && (
                    <motion.button
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        onClick={toggleVoice}
                        className={cn(
                            "p-2 rounded-lg transition-all",
                            isVoiceEnabled
                                ? "bg-green-500/20 text-green-400 border border-green-500/30"
                                : "bg-slate-800/50 text-slate-400 border border-white/10 hover:border-white/20"
                        )}
                        title={isVoiceEnabled ? "Disable Voice" : "Enable Voice"}
                    >
                        {isVoiceEnabled ? <Volume2 size={20} /> : <VolumeX size={20} />}
                    </motion.button>
                )}

                {/* God Mode Toggle */}
                <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={toggleGodMode}
                    className={cn(
                        "flex items-center gap-2 px-4 py-2 rounded-lg transition-all border",
                        showGodMode
                            ? "bg-primary-saffron/20 text-primary-saffron border-primary-saffron/30"
                            : "bg-slate-800/50 text-slate-400 border-white/10 hover:border-white/20"
                    )}
                >
                    <Brain size={18} />
                    <span className="text-sm font-medium">God Mode</span>
                </motion.button>
            </div>
        </div>
    );
};

export default TopBar;
