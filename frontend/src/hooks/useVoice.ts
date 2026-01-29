import { useRef, useCallback, useEffect } from 'react';
import { useChatStore } from '../stores/useChatStore';

interface SpeechRecognitionEvent extends Event {
    results: SpeechRecognitionResultList;
    resultIndex: number;
}

interface SpeechRecognition extends EventTarget {
    continuous: boolean;
    interimResults: boolean;
    lang: string;
    start(): void;
    stop(): void;
    abort(): void;
    onstart: ((this: SpeechRecognition, ev: Event) => any) | null;
    onend: ((this: SpeechRecognition, ev: Event) => any) | null;
    onresult: ((this: SpeechRecognition, ev: SpeechRecognitionEvent) => any) | null;
    onerror: ((this: SpeechRecognition, ev: Event) => any) | null;
}

declare global {
    interface Window {
        SpeechRecognition: new () => SpeechRecognition;
        webkitSpeechRecognition: new () => SpeechRecognition;
    }
}

// Language configuration for natural speech
const LANGUAGE_CONFIG: Record<string, {
    sttCode: string;
    ttsCode: string;
    voicePreference: string[];
    rate: number;
    pitch: number;
    volume: number;
}> = {
    'en': {
        sttCode: 'en-US',
        ttsCode: 'en-US',
        voicePreference: ['Google US English', 'Microsoft Zira', 'Samantha'],
        rate: 0.95,
        pitch: 1.0,
        volume: 0.9,
    },
    'hi': {
        sttCode: 'hi-IN',
        ttsCode: 'hi-IN',
        voicePreference: ['Google हिन्दी', 'Hindi', 'Lekha'],
        rate: 0.88,
        pitch: 1.05,
        volume: 0.9,
    },
    'mr': {
        sttCode: 'mr-IN',
        ttsCode: 'mr-IN',
        voicePreference: ['Marathi', 'Google मराठी'],
        rate: 0.88,
        pitch: 1.0,
        volume: 0.9,
    },
    'ta': {
        sttCode: 'ta-IN',
        ttsCode: 'ta-IN',
        voicePreference: ['Tamil', 'Google தமிழ்', 'Mohan'],
        rate: 0.85,
        pitch: 1.0,
        volume: 0.9,
    },
    'gu': {
        sttCode: 'gu-IN',
        ttsCode: 'gu-IN',
        voicePreference: ['Gujarati', 'Google ગુજરાતી'],
        rate: 0.88,
        pitch: 1.0,
        volume: 0.9,
    },
    'kn': {
        sttCode: 'kn-IN',
        ttsCode: 'kn-IN',
        voicePreference: ['Kannada', 'Google ಕನ್ನಡ'],
        rate: 0.85,
        pitch: 1.0,
        volume: 0.9,
    },
    'te': {
        sttCode: 'te-IN',
        ttsCode: 'te-IN',
        voicePreference: ['Telugu', 'Google తెలుగు'],
        rate: 0.85,
        pitch: 1.0,
        volume: 0.9,
    },
    'ml': {
        sttCode: 'ml-IN',
        ttsCode: 'ml-IN',
        voicePreference: ['Malayalam', 'Google മലയാളം'],
        rate: 0.85,
        pitch: 1.0,
        volume: 0.9,
    },
    'pa': {
        sttCode: 'pa-IN',
        ttsCode: 'pa-IN',
        voicePreference: ['Punjabi', 'Google ਪੰਜਾਬੀ'],
        rate: 0.88,
        pitch: 1.0,
        volume: 0.9,
    },
};

export const useVoice = () => {
    const language = useChatStore(state => state.language);
    const isVoiceEnabled = useChatStore(state => state.isVoiceEnabled);
    const isRecording = useChatStore(state => state.isRecording);
    const setRecording = useChatStore(state => state.setRecording);
    const isSpeaking = useChatStore(state => state.isSpeaking);
    const setIsSpeaking = useChatStore(state => state.setIsSpeaking);
    const isVoiceSupported = useChatStore(state => state.isVoiceSupported);
    const setVoiceSupported = useChatStore(state => state.setVoiceSupported);
    const transcript = useChatStore(state => state.currentTranscript);
    const setTranscript = useChatStore(state => state.setCurrentTranscript);

    const recognitionRef = useRef<SpeechRecognition | null>(null);
    const synthRef = useRef<SpeechSynthesis | null>(null);
    const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
    const speakQueueRef = useRef<string[]>([]);

    // Check browser support
    useEffect(() => {
        const hasSTT = 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window;
        const hasTTS = 'speechSynthesis' in window;
        setVoiceSupported(hasSTT && hasTTS);

        if (hasTTS) {
            synthRef.current = window.speechSynthesis;
        }
    }, [setVoiceSupported]);

    const getLangConfig = (lang: string) => {
        return LANGUAGE_CONFIG[lang] || LANGUAGE_CONFIG['en'];
    };

    const findBestVoice = (lang: string): SpeechSynthesisVoice | null => {
        if (!synthRef.current) return null;

        const config = getLangConfig(lang);
        const voices = synthRef.current.getVoices();

        if (voices.length === 0) return null;

        let bestVoice = voices.find(v => v.lang === config.ttsCode);
        if (!bestVoice) {
            bestVoice = voices.find(v => v.lang.startsWith(lang));
        }
        if (!bestVoice) {
            for (const preference of config.voicePreference) {
                bestVoice = voices.find(v =>
                    v.name.toLowerCase().includes(preference.toLowerCase()) ||
                    v.name.includes(preference)
                );
                if (bestVoice) break;
            }
        }
        if (!bestVoice) {
            bestVoice = voices.find(v => v.lang.includes(lang));
        }

        return bestVoice || voices[0] || null;
    };

    const cleanTextForSpeech = (text: string): string => {
        return text
            .replace(/[*_`~\[\]()]/g, '')
            .replace(/#+\s/g, '')
            .replace(/\n+/g, '. ')
            .replace(/\s+/g, ' ')
            .replace(/([.!?])\s+/g, '$1 ')
            .trim();
    };

    const splitTextIntoChunks = (text: string, maxLength: number = 500): string[] => {
        const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
        const chunks: string[] = [];
        let currentChunk = '';

        for (const sentence of sentences) {
            const trimmedSentence = sentence.trim();
            if ((currentChunk + trimmedSentence).length > maxLength) {
                if (currentChunk) chunks.push(currentChunk.trim());
                currentChunk = trimmedSentence;
            } else {
                currentChunk += (currentChunk ? ' ' : '') + trimmedSentence;
            }
        }

        if (currentChunk) chunks.push(currentChunk.trim());
        return chunks.filter(chunk => chunk.length > 0);
    };

    const startRecording = useCallback(() => {
        // Don't start recording if currently speaking or already recording
        if (!isVoiceSupported || isRecording || isSpeaking) return;

        try {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            const recognition = new SpeechRecognition();
            const config = getLangConfig(language);

            recognition.continuous = false;
            recognition.interimResults = true;
            recognition.lang = config.sttCode;

            recognition.onstart = () => {
                setRecording(true);
                setTranscript('');
            };

            recognition.onresult = (event: SpeechRecognitionEvent) => {
                let finalTranscript = '';
                let interimTranscript = '';

                for (let i = event.resultIndex; i < event.results.length; i++) {
                    const transcript = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {
                        finalTranscript += transcript + ' ';
                    } else {
                        interimTranscript += transcript;
                    }
                }

                setTranscript(finalTranscript || interimTranscript);
            };

            recognition.onend = () => {
                setRecording(false);
            };

            recognition.onerror = () => {
                setRecording(false);
            };

            recognition.start();
            recognitionRef.current = recognition;
        } catch (error) {
            console.error('Failed to start speech recognition:', error);
            setRecording(false);
        }
    }, [isVoiceSupported, isRecording, isSpeaking, language, setRecording, setTranscript]);

    const stopRecording = useCallback(() => {
        if (recognitionRef.current) {
            recognitionRef.current.stop();
        }
    }, []);

    const speak = useCallback((text: string) => {
        if (!synthRef.current || !isVoiceEnabled) return;

        // CRITICAL: Stop any ongoing recording before speaking to prevent feedback loop
        if (recognitionRef.current && isRecording) {
            recognitionRef.current.stop();
            setRecording(false);
        }

        synthRef.current.cancel();
        setIsSpeaking(false);
        speakQueueRef.current = [];

        const cleanText = cleanTextForSpeech(text);
        if (!cleanText) return;

        const config = getLangConfig(language);
        const voice = findBestVoice(language);
        const chunks = splitTextIntoChunks(cleanText);
        speakQueueRef.current = chunks;

        const speakChunk = (index: number) => {
            if (index >= chunks.length) {
                setIsSpeaking(false);
                return;
            }

            const utterance = new SpeechSynthesisUtterance(chunks[index]);

            if (voice) {
                utterance.voice = voice;
            }

            utterance.rate = config.rate;
            utterance.pitch = config.pitch;
            utterance.volume = config.volume;
            utterance.lang = config.ttsCode;

            utterance.onend = () => {
                setTimeout(() => speakChunk(index + 1), 300);
            };

            utterance.onerror = () => {
                setIsSpeaking(false);
            };

            setIsSpeaking(true);
            utteranceRef.current = utterance;
            synthRef.current!.speak(utterance);
        };

        speakChunk(0);
    }, [isVoiceEnabled, language, isRecording, setRecording, setIsSpeaking]);

    const stopSpeaking = useCallback(() => {
        if (synthRef.current) {
            synthRef.current.cancel();
            setIsSpeaking(false);
            speakQueueRef.current = [];
        }
    }, [setIsSpeaking]);

    const clearTranscript = useCallback(() => {
        setTranscript('');
    }, [setTranscript]);

    return {
        isSupported: isVoiceSupported,
        isRecording,
        isSpeaking,
        transcript,
        startRecording,
        stopRecording,
        speak,
        stopSpeaking,
        clearTranscript,
    };
};