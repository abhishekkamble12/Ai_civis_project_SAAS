/**
 * 🎤 LiveKit Voice Component - ChatGPT-Level Voice Experience
 * 
 * This component provides a ChatGPT Voice Mode-like experience:
 * - Real-time voice conversations with AI
 * - Natural interruptions (barge-in)
 * - Visual feedback (waveforms, status)
 * - Session persistence
 * - Multilingual support
 * 
 * Usage:
 *   <LiveKitVoice language="en" userId="user-123" />
 */

import { useEffect, useRef, useState } from 'react';
import { Room, RoomEvent, Track } from 'livekit-client';
import { motion, AnimatePresence } from 'framer-motion';
import { Mic, MicOff, Phone, PhoneOff, Volume2 } from 'lucide-react';

interface LiveKitVoiceProps {
    language?: string;
    userId?: string;
    sessionId?: string;
    onTranscript?: (text: string, isFinal: boolean) => void;
    onResponse?: (text: string) => void;
    onError?: (error: Error) => void;
}

interface ConnectionState {
    status: 'disconnected' | 'connecting' | 'connected' | 'error';
    message: string;
}

export const LiveKitVoice = ({
    language = 'en',
    userId,
    sessionId,
    onTranscript,
    onResponse,
    onError,
}: LiveKitVoiceProps) => {
    const [connectionState, setConnectionState] = useState<ConnectionState>({
        status: 'disconnected',
        message: 'Not connected',
    });
    const [isConnected, setIsConnected] = useState(false);
    const [isMuted, setIsMuted] = useState(false);
    const [isSpeaking, setIsSpeaking] = useState(false);
    const [isListening, setIsListening] = useState(false);
    const [_audioLevel, setAudioLevel] = useState(0);
    const [transcript, setTranscript] = useState('');
    const [agentResponse, setAgentResponse] = useState('');

    const roomRef = useRef<Room | null>(null);
    const audioElementRef = useRef<HTMLAudioElement | null>(null);

    // Get LiveKit token from backend
    const getToken = async (): Promise<string> => {
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

        const response = await fetch(`${apiUrl}/v1/voice/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: userId || `user-${Date.now()}`,
                session_id: sessionId || `session-${Date.now()}`,
                language: language,
            }),
        });

        if (!response.ok) {
            throw new Error(`Failed to get token: ${response.statusText}`);
        }

        const data = await response.json();
        return data.token;
    };

    // Connect to LiveKit room
    const connect = async () => {
        try {
            setConnectionState({ status: 'connecting', message: 'Connecting...' });

            // Get token from backend
            const token = await getToken();
            const wsUrl = import.meta.env.VITE_LIVEKIT_URL || 'wss://your-livekit-instance.livekit.cloud';

            // Create room
            const room = new Room({
                adaptiveStream: true,
                dynacast: true,
                videoCaptureDefaults: {
                    resolution: { width: 0, height: 0 }, // Audio only
                },
            });

            roomRef.current = room;

            // Set up event listeners
            room.on(RoomEvent.Connected, () => {
                console.log('✅ Connected to LiveKit room');
                setIsConnected(true);
                setConnectionState({ status: 'connected', message: 'Connected' });
            });

            room.on(RoomEvent.Disconnected, () => {
                console.log('❌ Disconnected from LiveKit room');
                setIsConnected(false);
                setConnectionState({ status: 'disconnected', message: 'Disconnected' });
            });

            room.on(RoomEvent.TrackSubscribed, (track, _publication, _participant) => {
                console.log('🎵 Track subscribed:', track.kind);

                if (track.kind === Track.Kind.Audio) {
                    // Attach audio track to audio element
                    const audioElement = track.attach();
                    audioElementRef.current = audioElement;
                    document.body.appendChild(audioElement);
                    audioElement.play();
                }
            });

            room.on(RoomEvent.TrackUnsubscribed, (track) => {
                console.log('🔇 Track unsubscribed:', track.kind);
                track.detach();
            });

            room.on(RoomEvent.DataReceived, (payload, _participant) => {
                // Handle data messages (transcripts, responses)
                const decoder = new TextDecoder();
                const message = JSON.parse(decoder.decode(payload));

                if (message.type === 'transcript') {
                    setTranscript(message.text);
                    setIsListening(true);
                    onTranscript?.(message.text, message.isFinal);
                } else if (message.type === 'response') {
                    setAgentResponse(message.text);
                    setIsSpeaking(true);
                    onResponse?.(message.text);
                } else if (message.type === 'speaking_start') {
                    setIsSpeaking(true);
                } else if (message.type === 'speaking_end') {
                    setIsSpeaking(false);
                } else if (message.type === 'listening_start') {
                    setIsListening(true);
                } else if (message.type === 'listening_end') {
                    setIsListening(false);
                }
            });

            room.on(RoomEvent.AudioPlaybackStatusChanged, () => {
                // Handle audio playback changes
                const isPlaying = room.canPlaybackAudio;
                console.log('🔊 Audio playback:', isPlaying);
            });

            // Connect to room
            await room.connect(wsUrl, token);

            // Enable microphone
            await room.localParticipant.setMicrophoneEnabled(true);

        } catch (error) {
            console.error('❌ Failed to connect:', error);
            setConnectionState({
                status: 'error',
                message: error instanceof Error ? error.message : 'Connection failed',
            });
            onError?.(error instanceof Error ? error : new Error('Connection failed'));
        }
    };

    // Disconnect from LiveKit room
    const disconnect = async () => {
        if (roomRef.current) {
            await roomRef.current.disconnect();
            roomRef.current = null;
        }

        if (audioElementRef.current) {
            audioElementRef.current.remove();
            audioElementRef.current = null;
        }

        setIsConnected(false);
        setConnectionState({ status: 'disconnected', message: 'Disconnected' });
    };

    // Toggle mute
    const toggleMute = async () => {
        if (roomRef.current) {
            const newMutedState = !isMuted;
            await roomRef.current.localParticipant.setMicrophoneEnabled(!newMutedState);
            setIsMuted(newMutedState);
        }
    };

    // Monitor audio levels
    useEffect(() => {
        if (!isConnected || !roomRef.current) return;

        const interval = setInterval(() => {
            const localTrack = roomRef.current?.localParticipant.getTrackPublications().find(
                (pub) => pub.track?.kind === Track.Kind.Audio
            );
            if (localTrack && localTrack.track) {
                // Get audio level (0-1)
                const source = localTrack.track.source;
                const level = source ? 0.5 : 0; // Simplified, actual level requires AudioContext
                setAudioLevel(level);
            }
        }, 100);

        return () => clearInterval(interval);
    }, [isConnected]);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            disconnect();
        };
    }, []);

    return (
        <div className="flex flex-col items-center gap-4 p-6 bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl shadow-2xl">
            {/* Connection Status */}
            <div className="flex items-center gap-3">
                <div
                    className={`w-3 h-3 rounded-full ${connectionState.status === 'connected'
                        ? 'bg-green-500 animate-pulse'
                        : connectionState.status === 'connecting'
                            ? 'bg-yellow-500 animate-pulse'
                            : connectionState.status === 'error'
                                ? 'bg-red-500'
                                : 'bg-gray-500'
                        }`}
                />
                <span className="text-sm text-gray-300">{connectionState.message}</span>
            </div>

            {/* Waveform Visualization */}
            <AnimatePresence>
                {(isListening || isSpeaking) && (
                    <motion.div
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.8 }}
                        className="flex items-center gap-1 h-16"
                    >
                        {Array.from({ length: 24 }).map((_, i) => (
                            <motion.div
                                key={i}
                                className={`w-1 rounded-full ${isListening ? 'bg-blue-500' : 'bg-orange-500'
                                    }`}
                                animate={{
                                    height: [
                                        '20%',
                                        `${Math.random() * 80 + 20}%`,
                                        '20%',
                                    ],
                                }}
                                transition={{
                                    duration: 0.5,
                                    repeat: Infinity,
                                    delay: i * 0.05,
                                }}
                            />
                        ))}
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Transcript Display */}
            {transcript && (
                <div className="w-full p-4 bg-slate-800 rounded-lg">
                    <p className="text-sm text-gray-400 mb-1">You said:</p>
                    <p className="text-white">{transcript}</p>
                </div>
            )}

            {/* Agent Response Display */}
            {agentResponse && (
                <div className="w-full p-4 bg-slate-700 rounded-lg">
                    <p className="text-sm text-gray-400 mb-1">AI:</p>
                    <p className="text-white">{agentResponse}</p>
                </div>
            )}

            {/* Control Buttons */}
            <div className="flex gap-4">
                {!isConnected ? (
                    <motion.button
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        onClick={connect}
                        disabled={connectionState.status === 'connecting'}
                        className="flex items-center gap-2 px-6 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 text-white rounded-full font-medium transition-colors"
                    >
                        <Phone className="w-5 h-5" />
                        {connectionState.status === 'connecting' ? 'Connecting...' : 'Start Call'}
                    </motion.button>
                ) : (
                    <>
                        <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            onClick={toggleMute}
                            className={`flex items-center gap-2 px-6 py-3 rounded-full font-medium transition-colors ${isMuted
                                ? 'bg-red-600 hover:bg-red-700'
                                : 'bg-blue-600 hover:bg-blue-700'
                                } text-white`}
                        >
                            {isMuted ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
                            {isMuted ? 'Unmute' : 'Mute'}
                        </motion.button>

                        <motion.button
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            onClick={disconnect}
                            className="flex items-center gap-2 px-6 py-3 bg-red-600 hover:bg-red-700 text-white rounded-full font-medium transition-colors"
                        >
                            <PhoneOff className="w-5 h-5" />
                            End Call
                        </motion.button>
                    </>
                )}
            </div>

            {/* Status Indicators */}
            <div className="flex gap-4 text-sm">
                {isListening && (
                    <div className="flex items-center gap-2 text-blue-400">
                        <Volume2 className="w-4 h-4 animate-pulse" />
                        Listening...
                    </div>
                )}
                {isSpeaking && (
                    <div className="flex items-center gap-2 text-orange-400">
                        <Volume2 className="w-4 h-4 animate-pulse" />
                        AI Speaking...
                    </div>
                )}
            </div>
        </div>
    );
};

export default LiveKitVoice;
