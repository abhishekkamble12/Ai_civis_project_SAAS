import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 30000,
});

export interface ChatRequest {
    user_id: string;
    session_id: string;
    message: string;
    user_language?: string;
}

export interface ChatResponse {
    session_id: string;
    reply: string;
    routed_agent: 'healthcare' | 'legal' | 'procedure' | 'rag_expert' | null;
    dynamic_components?: any[];
}

export interface HistoryMessage {
    role: 'user' | 'assistant';
    content: string;
    agent_name: string | null;
    created_at: string;
}

export interface HistoryResponse {
    session_id: string;
    messages: HistoryMessage[];
}

export const sendChatMessage = async (data: ChatRequest): Promise<ChatResponse> => {
    const response = await api.post<ChatResponse>('/v1/chat', data);
    return response.data;
};

export const getChatHistory = async (sessionId: string): Promise<HistoryResponse> => {
    const response = await api.get<HistoryResponse>(`/v1/history/${sessionId}`);
    return response.data;
};

// Streaming support (if backend supports SSE)
export const sendChatMessageStream = async (
    data: ChatRequest,
    onChunk: (chunk: string) => void,
    onComplete: (fullResponse: ChatResponse) => void,
    onError: (error: Error) => void
) => {
    try {
        const response = await fetch(`${API_BASE_URL}/v1/chat/stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const reader = response.body?.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        if (!reader) {
            throw new Error('No reader available');
        }

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        if (data.chunk) {
                            onChunk(data.chunk);
                        }
                        if (data.done) {
                            onComplete(data);
                            return;
                        }
                    } catch (e) {
                        // Skip invalid JSON
                    }
                }
            }
        }
    } catch (error) {
        onError(error as Error);
    }
};
