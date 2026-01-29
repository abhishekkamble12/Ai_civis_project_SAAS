import { useEffect, useCallback } from 'react';
import { useChatStore, type Message } from '../stores/useChatStore';
import { DEMO_SCRIPT } from '../lib/demoScript';
import { toast } from 'sonner';

export const useDemo = () => {
    const {
        addMessage,
        updateAgentActivity,
        createSession,
        setShowHero
    } = useChatStore();

    // We don't use the full speak function from useVoice because we want more control,
    // but in a real demo we might want the TTS. For now, let's just simulate the visual "user speaking".
    // If we want TTS for the AI, ChatBubble handles that via its own useEffect.

    const runDemo = useCallback(async () => {
        toast.info('🚀 Starting Demo Scenario...');

        // Ensure we are in the chat view
        setShowHero(false);

        // Create a new fresh session
        const sessionId = createSession('Maternity Benefits Demo');

        for (const step of DEMO_SCRIPT) {
            if (step.type === 'wait') {
                await new Promise(resolve => setTimeout(resolve, step.delay || 1000));
            } else if (step.type === 'message') {
                const message = {
                    ...step.data,
                    id: crypto.randomUUID(),
                    timestamp: Date.now(),
                } as Message;

                addMessage(sessionId, message);
            } else if (step.type === 'activity') {
                const { agentId, ...activityData } = step.data;
                updateAgentActivity(agentId, activityData);
            } else if (step.type === 'voice') {
                // Simulate user voice input visually if needed
                // For now, we just skip this as the message will appear
            }
        }

        toast.success('✨ Demo Scenario Complete');

    }, [addMessage, updateAgentActivity, createSession, setShowHero]);

    // Keyboard shortcut handler
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.shiftKey && e.key === 'D') {
                e.preventDefault();
                runDemo();
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [runDemo]);

    return { runDemo };
};
