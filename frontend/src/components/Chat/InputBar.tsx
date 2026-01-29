import { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Send, Languages, Paperclip, Mic, MicOff } from 'lucide-react';
import { useChat } from '../../hooks/useChat';
import { useVoice } from '../../hooks/useVoice';
import { useChatStore } from '../../stores/useChatStore';
import { cn } from '../../lib/utils';
import VoiceWaveform from '../Voice/VoiceWaveform';
import { soundEffects } from '../../lib/soundEffects';
import { toast } from 'sonner';

const InputBar = () => {
    const [message, setMessage] = useState('');
    const { sendMessage, isLoading, error } = useChat();
    const { isVoiceEnabled, toggleVoice } = useChatStore();
    const {
        isSupported: isVoiceSupported,
        isRecording,
        isSpeaking,
        transcript,
        startRecording,
        stopRecording,
        clearTranscript
    } = useVoice();

    const textareaRef = useRef<HTMLTextAreaElement>(null);
    const containerRef = useRef<HTMLDivElement>(null);

    // Update message with voice transcript
    useEffect(() => {
        if (transcript && isVoiceEnabled) {
            setMessage(transcript);
        }
    }, [transcript, isVoiceEnabled]);

    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
        }
    }, [message]);

    const handleSend = () => {
        if (!message.trim() || isLoading) return;
        soundEffects.playMessageSent(); // Play send sound
        sendMessage(message.trim());
        setMessage('');
        clearTranscript();
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleVoiceToggle = () => {
        if (!isVoiceSupported) {
            toast.error("Speech recognition not supported in this browser");
            return;
        }

        if (isRecording) {
            stopRecording();
        } else {
            // Start recording immediately
            startRecording();
            // Also enable voice output if it was disabled
            if (!isVoiceEnabled) {
                toggleVoice();
            }
        }
    };

    const getPlaceholder = () => {
        if (isRecording) return "Listening...";
        if (isVoiceEnabled && transcript) return transcript;
        return "Ask about PM-JAY, Legal Rights, or Policy guidance...";
    };

    return (
        <div className="absolute bottom-0 left-0 w-full p-4 md:p-8 bg-gradient-to-t from-background-indigo via-background-indigo/90 to-transparent pointer-events-none">
            <motion.div
                ref={containerRef}
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                className="max-w-4xl mx-auto glass rounded-2xl p-2 flex flex-col gap-2 pointer-events-auto shadow-2xl transition-all hover:border-white/20"
            >
                {/* Error Display */}
                {error && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mx-2 p-2 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm"
                    >
                        Failed to send message. Please try again.
                    </motion.div>
                )}

                {/* Voice Waveform */}
                {(isRecording || isSpeaking) && (
                    <div className="mx-2 mb-2">
                        <VoiceWaveform isRecording={isRecording} isSpeaking={isSpeaking} />
                    </div>
                )}

                <div className="flex items-end gap-2">
                    {/* Action Buttons */}
                    <div className="flex pb-2 px-2 gap-1">
                        <button className="p-2 text-slate-500 hover:text-primary-saffron transition-colors rounded-lg hover:bg-white/5" title="Attach Document">
                            <Paperclip size={20} />
                        </button>
                        <button className="p-2 text-slate-500 hover:text-primary-saffron transition-colors rounded-lg hover:bg-white/5" title="Translate">
                            <Languages size={20} />
                        </button>
                        {isVoiceSupported && (
                            <motion.button
                                onClick={handleVoiceToggle}
                                whileHover={{ scale: 1.1 }}
                                whileTap={{ scale: 0.9 }}
                                className={cn(
                                    "p-2 transition-colors rounded-lg hover:bg-white/5 relative",
                                    isVoiceEnabled || isRecording
                                        ? "text-primary-saffron"
                                        : "text-slate-500 hover:text-primary-saffron"
                                )}
                                title={isRecording ? "Stop Recording" : isVoiceEnabled ? "Start Recording" : "Enable Voice"}
                            >
                                {isRecording ? <MicOff size={20} /> : <Mic size={20} />}
                                {isRecording && (
                                    <motion.span
                                        animate={{ scale: [1, 1.2, 1] }}
                                        transition={{ duration: 1, repeat: Infinity }}
                                        className="absolute top-0 right-0 w-2 h-2 bg-red-500 rounded-full"
                                    />
                                )}
                            </motion.button>
                        )}
                    </div>

                    {/* Text Area */}
                    <textarea
                        ref={textareaRef}
                        value={message}
                        onChange={(e) => setMessage(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder={getPlaceholder()}
                        rows={1}
                        className="flex-1 bg-transparent border-none focus:ring-0 text-slate-100 placeholder:text-slate-500 py-3 resize-none max-h-[200px] overflow-y-auto custom-scrollbar"
                        disabled={isRecording}
                    />

                    {/* Send Button */}
                    <motion.button
                        onClick={handleSend}
                        disabled={!message.trim() || isLoading}
                        whileHover={{ scale: message.trim() && !isLoading ? 1.05 : 1 }}
                        whileTap={{ scale: message.trim() && !isLoading ? 0.95 : 1 }}
                        className={cn(
                            "p-3 rounded-xl transition-all shadow-lg flex items-center justify-center",
                            message.trim() && !isLoading
                                ? "bg-primary-saffron text-white shadow-primary-saffron/20"
                                : "bg-slate-800 text-slate-500 opacity-50 cursor-not-allowed"
                        )}
                    >
                        {isLoading ? (
                            <div className="w-5 h-5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                        ) : (
                            <Send size={20} />
                        )}
                    </motion.button>
                </div>
            </motion.div>
        </div>
    );
};

export default InputBar;
