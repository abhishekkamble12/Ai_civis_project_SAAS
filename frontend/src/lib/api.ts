import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 30000, // 30 second timeout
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
}

export const sendChatMessage = async (data: ChatRequest): Promise<ChatResponse> => {
    const response = await api.post<ChatResponse>('/v1/chat', data);
    return response.data;
};
