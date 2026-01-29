import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    agent?: string;
    timestamp: number;
}

export interface Session {
    id: string;
    title: string;
    lastUpdate: number;
}

interface ChatState {
    userId: string;
    activeSessionId: string | null;
    sessions: Session[];
    messages: Record<string, Message[]>;
    language: string;
    isVoiceEnabled: boolean;
    isRecording: boolean;

    // Actions
    setUserId: (id: string) => void;
    setActiveSession: (id: string) => void;
    addMessage: (sessionId: string, message: Message) => void;
    setMessages: (sessionId: string, messages: Message[]) => void;
    createSession: (title: string) => string;
    setLanguage: (lang: string) => void;
    toggleVoice: () => void;
    setRecording: (recording: boolean) => void;
}

export const useChatStore = create<ChatState>()(
    persist(
        (set) => ({
            userId: 'user-' + Math.random().toString(36).substring(7),
            activeSessionId: null,
            sessions: [],
            messages: {},
            language: 'en',
            isVoiceEnabled: false,
            isRecording: false,

            setUserId: (id) => set({ userId: id }),

            setActiveSession: (id) => set({ activeSessionId: id }),

            addMessage: (sessionId, message) =>
                set((state) => ({
                    messages: {
                        ...state.messages,
                        [sessionId]: [...(state.messages[sessionId] || []), message]
                    }
                })),

            setMessages: (sessionId, messages) =>
                set((state) => ({
                    messages: {
                        ...state.messages,
                        [sessionId]: messages
                    }
                })),

            createSession: (title) => {
                const id = crypto.randomUUID();
                set((state) => ({
                    sessions: [{ id, title, lastUpdate: Date.now() }, ...state.sessions],
                    activeSessionId: id,
                    messages: { ...state.messages, [id]: [] }
                }));
                return id;
            },

            setLanguage: (lang) => set({ language: lang }),

            toggleVoice: () => set((state) => ({ isVoiceEnabled: !state.isVoiceEnabled })),

            setRecording: (recording) => set({ isRecording: recording }),
        }),
        {
            name: 'techsprint-chat-storage',
        }
    )
);
