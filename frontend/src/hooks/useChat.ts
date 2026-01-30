import { useState } from 'react';
import { streamChatMessage, fallbackChatMessage, type StreamingChatRequest } from '../lib/streamingApi';
import { useChatStore, type Message } from '../stores/useChatStore';
import { toast } from 'sonner';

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
    const {
        userId,
        activeSessionId,
        addMessage,
        language,
        updateAgentActivity,
        setStreamingMessage
    } = useChatStore();

    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<Error | null>(null);

    const sendMessage = async (content: string) => {
        if (!activeSessionId || !content.trim()) return;

        setIsLoading(true);
        setError(null);

        // Add user message immediately
        const userMessage: Message = {
            id: crypto.randomUUID(),
            role: 'user',
            content,
            timestamp: Date.now(),
        };
        addMessage(activeSessionId, userMessage);

        // Prepare request
        const request: StreamingChatRequest = {
            user_id: userId,
            session_id: activeSessionId,
            message: content,
            user_language: LANGUAGE_MAP[language] || 'English',
        };

        // Update supervisor status
        updateAgentActivity('supervisor', {
            status: 'thinking',
            thought: 'Analyzing your request...'
        });

        try {
            // Try streaming first, fallback to standard POST if it fails
            await streamChatMessage(request, {
                onChunk: (chunk: string) => {
                    // Update streaming message by appending chunk
                    const currentMsg = useChatStore.getState().currentStreamingMessage;
                    setStreamingMessage((currentMsg || '') + chunk);
                },
                onAgentUpdate: (agentId: string, status: string, thought?: string) => {
                    // Update agent activity in real-time
                    updateAgentActivity(agentId, {
                        status: status as any,
                        thought: thought || `${status}...`
                    });
                },
                onToolCall: (toolName: string, args: any) => {
                    // Show tool call notification
                    console.log('Tool call:', toolName, args);
                    toast.info(`Using ${toolName}`, { duration: 1000 });
                },
                onComplete: (fullResponse: string, routedAgent?: string, dynamicComponents?: any[]) => {
                    // Create bot message
                    const botMessage: Message = {
                        id: crypto.randomUUID(),
                        role: 'assistant',
                        content: fullResponse,
                        agent: routedAgent,
                        timestamp: Date.now(),
                        dynamicComponents,
                    };

                    addMessage(activeSessionId!, botMessage);
                    setStreamingMessage(null);
                    setIsLoading(false);

                    // Reset agent activities after a delay
                    setTimeout(() => {
                        if (routedAgent) {
                            updateAgentActivity(routedAgent, { status: 'idle' });
                        }
                        updateAgentActivity('supervisor', { status: 'idle' });
                    }, 2000);
                },
                onError: async (streamError: Error) => {
                    console.warn('Streaming failed, falling back to standard POST:', streamError);

                    // Fallback to standard POST
                    try {
                        await fallbackChatMessage(request, {
                            onComplete: (fullResponse: string, routedAgent?: string, dynamicComponents?: any[]) => {
                                const botMessage: Message = {
                                    id: crypto.randomUUID(),
                                    role: 'assistant',
                                    content: fullResponse,
                                    agent: routedAgent,
                                    timestamp: Date.now(),
                                    dynamicComponents,
                                };

                                addMessage(activeSessionId!, botMessage);
                                setStreamingMessage(null);
                                setIsLoading(false);

                                setTimeout(() => {
                                    if (routedAgent) {
                                        updateAgentActivity(routedAgent, { status: 'idle' });
                                    }
                                    updateAgentActivity('supervisor', { status: 'idle' });
                                }, 2000);
                            },
                            onError: (fallbackError: Error) => {
                                setError(fallbackError);
                                setIsLoading(false);
                                setStreamingMessage(null);
                                updateAgentActivity('supervisor', { status: 'idle' });
                                toast.error('Failed to send message. Please try again.');
                            },
                        });
                    } catch (fallbackError) {
                        setError(fallbackError as Error);
                        setIsLoading(false);
                        setStreamingMessage(null);
                        updateAgentActivity('supervisor', { status: 'idle' });
                        toast.error('Failed to send message. Please try again.');
                    }
                },
            });
        } catch (err) {
            setError(err as Error);
            setIsLoading(false);
            setStreamingMessage(null);
            updateAgentActivity('supervisor', { status: 'idle' });
            toast.error('Failed to send message. Please try again.');
        }
    };

    return {
        sendMessage,
        isLoading,
        error,
    };
};

