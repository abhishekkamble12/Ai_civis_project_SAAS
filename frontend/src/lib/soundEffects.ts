/**
 * Sound effects using Web Audio API
 * Subtle audio feedback for agent activation and interactions
 */

class SoundEffects {
    private context: AudioContext | null = null;
    private enabled: boolean = true;

    constructor() {
        if (typeof window !== 'undefined' && (window.AudioContext || (window as any).webkitAudioContext)) {
            this.context = new (window.AudioContext || (window as any).webkitAudioContext)();
        }
    }

    enable() {
        this.enabled = true;
    }

    disable() {
        this.enabled = false;
    }

    /**
     * Agent activation sound - subtle sci-fi whoosh
     */
    playAgentActivation(frequency: number = 440) {
        if (!this.enabled || !this.context) return;

        const oscillator = this.context.createOscillator();
        const gainNode = this.context.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(this.context.destination);

        oscillator.frequency.setValueAtTime(frequency, this.context.currentTime);
        oscillator.frequency.exponentialRampToValueAtTime(
            frequency * 0.5,
            this.context.currentTime + 0.3
        );

        gainNode.gain.setValueAtTime(0.15, this.context.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.3
        );

        oscillator.start(this.context.currentTime);
        oscillator.stop(this.context.currentTime + 0.3);
    }

    /**
     * Message sent confirmation - quick beep
     */
    playMessageSent() {
        if (!this.enabled || !this.context) return;

        const oscillator = this.context.createOscillator();
        const gainNode = this.context.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(this.context.destination);

        oscillator.frequency.setValueAtTime(800, this.context.currentTime);
        gainNode.gain.setValueAtTime(0.1, this.context.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.1
        );

        oscillator.start(this.context.currentTime);
        oscillator.stop(this.context.currentTime + 0.1);
    }

    /**
     * Error alert - descending tone
     */
    playError() {
        if (!this.enabled || !this.context) return;

        const oscillator = this.context.createOscillator();
        const gainNode = this.context.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(this.context.destination);

        oscillator.frequency.setValueAtTime(600, this.context.currentTime);
        oscillator.frequency.exponentialRampToValueAtTime(
            300,
            this.context.currentTime + 0.2
        );

        gainNode.gain.setValueAtTime(0.12, this.context.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.2
        );

        oscillator.start(this.context.currentTime);
        oscillator.stop(this.context.currentTime + 0.2);
    }

    /**
     * Thinking pulse - rhythmic low tone
     */
    playThinking() {
        if (!this.enabled || !this.context) return;

        const oscillator = this.context.createOscillator();
        const gainNode = this.context.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(this.context.destination);

        oscillator.frequency.setValueAtTime(220, this.context.currentTime);

        // Pulse effect
        gainNode.gain.setValueAtTime(0, this.context.currentTime);
        gainNode.gain.linearRampToValueAtTime(0.08, this.context.currentTime + 0.05);
        gainNode.gain.linearRampToValueAtTime(0, this.context.currentTime + 0.15);

        oscillator.start(this.context.currentTime);
        oscillator.stop(this.context.currentTime + 0.15);
    }

    /**
     * Success chime - rising notes
     */
    playSuccess() {
        if (!this.enabled || !this.context) return;

        const playNote = (freq: number, startTime: number) => {
            const oscillator = this.context!.createOscillator();
            const gainNode = this.context!.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(this.context!.destination);

            oscillator.frequency.setValueAtTime(freq, startTime);
            gainNode.gain.setValueAtTime(0.08, startTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, startTime + 0.15);

            oscillator.start(startTime);
            oscillator.stop(startTime + 0.15);
        };

        const now = this.context.currentTime;
        playNote(523, now);         // C5
        playNote(659, now + 0.08);  // E5
        playNote(784, now + 0.16);  // G5
    }
}

// Singleton instance
export const soundEffects = new SoundEffects();

// Agent-specific frequencies (for variety)
export const AGENT_FREQUENCIES = {
    supervisor: 440,    // A4
    healthcare: 523,    // C5
    legal: 587,         // D5
    procedure: 659,     // E5
    rag_expert: 698,    // F5
};
