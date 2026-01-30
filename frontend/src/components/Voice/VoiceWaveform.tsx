import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';

interface VoiceWaveformProps {
    isRecording: boolean;
    isSpeaking: boolean;
    className?: string;
    barCount?: number;
    height?: number;
}

/**
 * Live waveform visualization using Web Audio API
 * Shows amplitude bars during recording/speaking with canvas rendering
 */
const VoiceWaveform = ({
    isRecording,
    isSpeaking,
    className = '',
    barCount = 24,
    height = 32
}: VoiceWaveformProps) => {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const animationRef = useRef<number>(undefined);
    const audioContextRef = useRef<AudioContext | null>(null);
    const analyzerRef = useRef<AnalyserNode | null>(null);
    const dataArrayRef = useRef<Uint8Array<ArrayBuffer> | null>(null);
    const streamRef = useRef<MediaStream | null>(null);

    // Initialize audio context for recording
    useEffect(() => {
        if (isRecording && !audioContextRef.current) {
            navigator.mediaDevices.getUserMedia({ audio: true })
                .then(stream => {
                    streamRef.current = stream;
                    const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)();
                    const analyzer = audioContext.createAnalyser();
                    const source = audioContext.createMediaStreamSource(stream);

                    analyzer.fftSize = 256;
                    source.connect(analyzer);

                    audioContextRef.current = audioContext;
                    analyzerRef.current = analyzer;
                    dataArrayRef.current = new Uint8Array(analyzer.frequencyBinCount);
                })
                .catch(err => console.error('Failed to get audio stream:', err));
        }

        return () => {
            if (streamRef.current) {
                streamRef.current.getTracks().forEach(track => track.stop());
                streamRef.current = null;
            }
            if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
                audioContextRef.current.close();
                audioContextRef.current = null;
            }
        };
    }, [isRecording]);

    // Animation loop
    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas || (!isRecording && !isSpeaking)) return;

        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const draw = () => {
            const width = canvas.width;
            const canvasHeight = canvas.height;

            ctx.clearRect(0, 0, width, canvasHeight);

            const barWidth = width / barCount;
            const barGap = barWidth * 0.2;
            const actualBarWidth = barWidth - barGap;

            // Get frequency data or simulate
            let amplitudes: number[] = [];

            if (isRecording && analyzerRef.current && dataArrayRef.current) {
                analyzerRef.current.getByteFrequencyData(dataArrayRef.current);

                // Sample the frequency data
                const step = Math.floor(dataArrayRef.current.length / barCount);
                for (let i = 0; i < barCount; i++) {
                    const index = i * step;
                    amplitudes.push(dataArrayRef.current[index] / 255);
                }
            } else if (isSpeaking) {
                // Simulate waveform for TTS
                for (let i = 0; i < barCount; i++) {
                    const wave = Math.sin(Date.now() / 200 + i * 0.5) * 0.5 + 0.5;
                    amplitudes.push(wave * 0.6);
                }
            } else {
                amplitudes = Array(barCount).fill(0.1);
            }

            // Draw bars
            for (let i = 0; i < barCount; i++) {
                const x = i * barWidth + barGap / 2;
                const amplitude = amplitudes[i];
                const barHeight = Math.max(amplitude * canvasHeight * 0.85, canvasHeight * 0.1);
                const y = (canvasHeight - barHeight) / 2;

                // Gradient based on state
                const gradient = ctx.createLinearGradient(x, y, x, y + barHeight);

                if (isRecording) {
                    // Rainbow gradient for recording
                    const hue = (i / barCount) * 360;
                    gradient.addColorStop(0, `hsl(${hue}, 85%, 65%)`);
                    gradient.addColorStop(1, `hsl(${hue}, 85%, 45%)`);
                } else if (isSpeaking) {
                    // Saffron gradient for speaking
                    gradient.addColorStop(0, '#FF9933');
                    gradient.addColorStop(1, '#F59E0B');
                }

                ctx.fillStyle = gradient;
                ctx.fillRect(x, y, actualBarWidth, barHeight);
            }

            animationRef.current = requestAnimationFrame(draw);
        };

        draw();

        return () => {
            if (animationRef.current) {
                cancelAnimationFrame(animationRef.current);
            }
        };
    }, [isRecording, isSpeaking, barCount]);

    // Set canvas size
    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const updateSize = () => {
            const rect = canvas.getBoundingClientRect();
            canvas.width = rect.width * window.devicePixelRatio;
            canvas.height = height * window.devicePixelRatio;

            const ctx = canvas.getContext('2d');
            if (ctx) {
                ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
            }
        };

        updateSize();
        window.addEventListener('resize', updateSize);
        return () => window.removeEventListener('resize', updateSize);
    }, [height]);

    if (!isRecording && !isSpeaking) return null;

    return (
        <motion.div
            initial={{ opacity: 0, scaleY: 0.8 }}
            animate={{ opacity: 1, scaleY: 1 }}
            exit={{ opacity: 0, scaleY: 0.8 }}
            transition={{ duration: 0.3 }}
            className={`overflow-hidden rounded-lg ${className}`}
        >
            <canvas
                ref={canvasRef}
                className="w-full"
                style={{ height: `${height}px` }}
            />
        </motion.div>
    );
};

export default VoiceWaveform;

