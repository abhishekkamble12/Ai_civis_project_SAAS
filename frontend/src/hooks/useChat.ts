import { useMutation } from '@tanstack/react-query';
import { sendChatMessage, type ChatRequest } from '../lib/api';
import { useChatStore, type Message } from '../stores/useChatStore';

// Map language codes to full names expected by backend translator
const LANGUAGE_MAP: Record<string, string> = {
    'en': 'English',
    'hi': 'Hindi',
    'mr': 'Marathi',
    'ta': 'Tamil',
    'gu': 'Gujarati',
    'kn': 'Kannada',
    'te': 'Telugu',
    'ml': 'Malayalam',
    'pa': 'Punjabi',
};

export const useChat = () => {
    const { userId, activeSessionId, addMessage, language } = useChatStore();

    const mutation = useMutation({
        mutationFn: (message: string) => {
            if (!activeSessionId) throw new Error('No active session');

            const request: ChatRequest = {
                user_id: userId,
                session_id: activeSessionId,
                message,
                user_language: LANGUAGE_MAP[language] || 'English',
            };

            return sendChatMessage(request);
        },
        onSuccess: (data) => {
            if (!activeSessionId) return;

            const botMessage: Message = {
                id: crypto.randomUUID(),
                role: 'assistant',
                content: data.reply,
                agent: data.routed_agent || undefined,
                timestamp: Date.now(),
            };

            addMessage(activeSessionId, botMessage);
        },
        retry: 2,
        retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    });

    const sendMessage = (content: string) => {
        if (!activeSessionId) return;

        const userMessage: Message = {
            id: crypto.randomUUID(),
            role: 'user',
            content,
            timestamp: Date.now(),
        };

        addMessage(activeSessionId, userMessage);
        mutation.mutate(content);
    };

    return {
        sendMessage,
        isLoading: mutation.isPending,
        error: mutation.error,
    };
};
