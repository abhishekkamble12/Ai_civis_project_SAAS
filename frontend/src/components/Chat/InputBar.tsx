import { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, Languages, Paperclip, Mic, MicOff } from 'lucide-react';
import { useChat } from '../../hooks/useChat';
import { useVoice } from '../../hooks/useVoice';
import { useChatStore } from '../../stores/useChatStore';
import { cn } from '../../lib/utils';
import gsap from 'gsap';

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
        sendMessage(message.trim());
        setMessage('');
        clearTranscript();

        // Pulse animation on send
        if (containerRef.current) {
            gsap.fromTo(containerRef.current,
                { scale: 1 },
                { scale: 0.98, duration: 0.1, yoyo: true, repeat: 1, ease: 'power1.inOut' }
            );
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleVoiceToggle = () => {
        if (!isVoiceSupported) return;

        if (isRecording) {
            stopRecording();
        } else if (isVoiceEnabled) {
            startRecording();
        } else {
            toggleVoice();
        }
    };

    const getPlaceholder = () => {
        if (isRecording) return "Listening...";
        if (isVoiceEnabled && transcript) return transcript;
        return "Ask about PM-JAY, Legal Rights, or Policy guidance...";
    };

    return (
        <div className="absolute bottom-0 left-0 w-full p-4 md:p-8 bg-gradient-to-t from-background-indigo via-background-indigo/90 to-transparent pointer-events-none">
            <div
                ref={containerRef}
                className="max-w-4xl mx-auto glass rounded-2xl p-2 flex flex-col gap-2 pointer-events-auto shadow-2xl transition-all hover:border-white/20"
            >
                {/* Error Display */}
                {error && (
                    <div className="mx-2 p-2 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">
                        Failed to send message. Please try again.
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
                            <button
                                onClick={handleVoiceToggle}
                                className={cn(
                                    "p-2 transition-colors rounded-lg hover:bg-white/5",
                                    isVoiceEnabled || isRecording
                                        ? "text-primary-saffron"
                                        : "text-slate-500 hover:text-primary-saffron"
                                )}
                                title={isRecording ? "Stop Recording" : isVoiceEnabled ? "Start Recording" : "Enable Voice"}
                            >
                                {isRecording ? <MicOff size={20} /> : <Mic size={20} />}
                            </button>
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

                    {/* Controls */}
                    <div className="flex items-center gap-2 pb-2 px-2">
                        {isRecording && (
                            <div className="flex items-center gap-1.5 h-10 px-3 bg-red-500/10 text-red-400 rounded-xl border border-red-500/20 animate-in fade-in zoom-in">
                                <div className="flex gap-1">
                                    {[12, 18, 14, 20, 10].map((h, i) => (
                                        <div
                                            key={i}
                                            className="w-1 bg-red-400 rounded-full animate-bounce"
                                            style={{ height: h, animationDelay: `${i * 0.1}s`, animationDuration: '0.6s' }}
                                        />
                                    ))}
                                </div>
                                <span className="text-xs font-bold uppercase tracking-wider">Recording</span>
                            </div>
                        )}

                        {isSpeaking && (
                            <div className="flex items-center gap-1.5 h-10 px-3 bg-green-500/10 text-green-400 rounded-xl border border-green-500/20 animate-in fade-in zoom-in">
                                <div className="flex gap-1">
                                    {[10, 16, 12, 18, 8].map((h, i) => (
                                        <div
                                            key={i}
                                            className="w-1 bg-green-400 rounded-full animate-pulse"
                                            style={{ height: h, animationDelay: `${i * 0.1}s` }}
                                        />
                                    ))}
                                </div>
                                <span className="text-xs font-bold uppercase tracking-wider">Speaking</span>
                            </div>
                        )}

                        {isVoiceEnabled && !isRecording && !isSpeaking && (
                            <div className="flex items-center gap-1.5 h-10 px-3 bg-teal-500/10 text-teal-400 rounded-xl border border-teal-500/20 animate-in fade-in zoom-in">
                                <Mic size={12} />
                                <span className="text-xs font-bold uppercase tracking-wider">Voice ON</span>
                            </div>
                        )}

                        <button
                            onClick={handleSend}
                            disabled={!message.trim() || isLoading}
                            className={cn(
                                "p-3 rounded-xl transition-all shadow-lg active:scale-95 flex items-center justify-center",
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
                        </button>
                    </div>
                </div>

                {/* Footer info */}
                <div className="flex items-center justify-between px-3 pb-1 text-[10px] text-slate-500 font-medium uppercase tracking-widest">
                    <div className="flex items-center gap-1.5">
                        <Sparkles size={10} className="text-primary-saffron" />
                        <span>AI Agent Status: Active • Multi-model Mode</span>
                        {!isVoiceSupported && (
                            <span className="text-yellow-500">• Voice Not Supported</span>
                        )}
                    </div>
                    <div>
                        Shift + Enter for new line
                    </div>
                </div>
            </div>
        </div>
    );
};

export default InputBar;