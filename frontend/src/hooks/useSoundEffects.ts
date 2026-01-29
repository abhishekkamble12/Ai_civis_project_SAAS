import { useCallback, useEffect, useRef } from 'react';
import { useChatStore } from '../stores/useChatStore';
import { soundEffects, AGENT_FREQUENCIES } from '../lib/soundEffects';

/**
 * Hook to manage sound effects for chat interactions
 * Plays sounds on agent activation, message send, etc.
 */
export const useSoundEffects = () => {
    const { agentActivities } = useChatStore();
    const prevActivitiesRef = useRef(agentActivities);
    const soundsEnabled = useRef(true);

    // Watch for agent status changes
    useEffect(() => {
        const prevActivities = prevActivitiesRef.current;
        const currentActivities = agentActivities;

        Object.entries(currentActivities).forEach(([agentId, activity]) => {
            const prevActivity = prevActivities[agentId];

            // Agent became active from idle/thinking
            if (activity.status === 'active' && prevActivity?.status !== 'active') {
                const frequency = AGENT_FREQUENCIES[agentId as keyof typeof AGENT_FREQUENCIES] || 440;
                soundEffects.playAgentActivation(frequency);
            }

            // Agent started thinking
            if (activity.status === 'thinking' && prevActivity?.status !== 'thinking') {
                soundEffects.playThinking();
            }
        });

        prevActivitiesRef.current = currentActivities;
    }, [agentActivities]);

    const playMessageSent = useCallback(() => {
        soundEffects.playMessageSent();
    }, []);

    const playSuccess = useCallback(() => {
        soundEffects.playSuccess();
    }, []);

    const playError = useCallback(() => {
        soundEffects.playError();
    }, []);

    const toggleSounds = useCallback(() => {
        soundsEnabled.current = !soundsEnabled.current;
        if (soundsEnabled.current) {
            soundEffects.enable();
        } else {
            soundEffects.disable();
        }
    }, []);

    return {
        playMessageSent,
        playSuccess,
        playError,
        toggleSounds,
        soundsEnabled: soundsEnabled.current,
    };
};
