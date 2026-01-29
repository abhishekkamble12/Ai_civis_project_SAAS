

export interface StreamChunk {
    type: 'chunk' | 'agent' | 'thought' | 'tool' | 'complete' | 'error';
    content?: string;
    agent_id?: string;
    agent_name?: string;
    status?: 'thinking' | 'active' | 'responding';
    thought?: string;
    tool_name?: string;
    tool_args?: any;
    dynamic_components?: any[];
    routed_agent?: string;
}

export interface StreamingChatRequest {
    user_id: string;
    session_id: string;
    message: string;
    user_language?: string;
}

/**
 * Stream chat responses with real-time agent updates
 * Connects to FastAPI backend SSE endpoint
 */
export async function streamChatMessage(
    request: StreamingChatRequest,
    callbacks: {
        onChunk: (chunk: string) => void;
        onAgentUpdate: (agentId: string, status: string, thought?: string) => void;
        onToolCall: (toolName: string, args: any) => void;
        onComplete: (fullResponse: string, routedAgent?: string, dynamicComponents?: any[]) => void;
        onError: (error: Error) => void;
    }
): Promise<void> {
    const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    let fullResponse = '';
    let routedAgent: string | undefined;
    let dynamicComponents: any[] | undefined;

    try {
        const response = await fetch(`${API_BASE_URL}/v1/chat/stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
            throw new Error('Stream not available');
        }

        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();

            if (done) {
                callbacks.onComplete(fullResponse, routedAgent, dynamicComponents);
                break;
            }

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
                if (!line.trim() || !line.startsWith('data: ')) continue;

                try {
                    const data: StreamChunk = JSON.parse(line.slice(6));

                    switch (data.type) {
                        case 'chunk':
                            if (data.content) {
                                fullResponse += data.content;
                                callbacks.onChunk(data.content);
                            }
                            break;

                        case 'agent':
                            if (data.agent_id && data.status) {
                                callbacks.onAgentUpdate(data.agent_id, data.status, data.thought);
                                if (data.status === 'active') {
                                    routedAgent = data.agent_id;
                                }
                            }
                            break;

                        case 'thought':
                            if (data.agent_id && data.thought) {
                                callbacks.onAgentUpdate(data.agent_id, 'thinking', data.thought);
                            }
                            break;

                        case 'tool':
                            if (data.tool_name) {
                                callbacks.onToolCall(data.tool_name, data.tool_args);
                            }
                            break;

                        case 'complete':
                            dynamicComponents = data.dynamic_components;
                            callbacks.onComplete(fullResponse, routedAgent, dynamicComponents);
                            return;

                        case 'error':
                            throw new Error(data.content || 'Stream error');
                    }
                } catch (e) {
                    console.warn('Failed to parse SSE data:', line, e);
                }
            }
        }
    } catch (error) {
        callbacks.onError(error as Error);
    }
}

/**
 * Fallback to standard POST if streaming not available
 */
export async function fallbackChatMessage(
    request: StreamingChatRequest,
    callbacks: {
        onComplete: (fullResponse: string, routedAgent?: string, dynamicComponents?: any[]) => void;
        onError: (error: Error) => void;
    }
): Promise<void> {
    const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

    try {
        const response = await fetch(`${API_BASE_URL}/v1/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        callbacks.onComplete(data.reply, data.routed_agent, data.dynamic_components);
    } catch (error) {
        callbacks.onError(error as Error);
    }
}
