import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    agent?: string;
    timestamp: number;
    dynamicComponents?: DynamicComponent[];
}

export interface DynamicComponent {
    type: 'form' | 'flowchart' | 'card' | 'action_plan';
    data: any;
}

export interface Session {
    id: string;
    title: string;
    lastUpdate: number;
}

export interface AgentActivity {
    agentId: string;
    agentName: string;
    status: 'idle' | 'thinking' | 'active' | 'responding';
    lastActivity: number;
    thought?: string;
}

interface ChatState {
    userId: string;
    activeSessionId: string | null;
    sessions: Session[];
    messages: Record<string, Message[]>;
    language: string;
    isVoiceEnabled: boolean;
    isRecording: boolean;
    isSpeaking: boolean;
    isVoiceSupported: boolean;
    showHero: boolean;
    showGodMode: boolean;
    agentActivities: Record<string, AgentActivity>;
    currentStreamingMessage: string | null;
    currentTranscript: string;

    // Actions
    setUserId: (id: string) => void;
    setActiveSession: (id: string) => void;
    addMessage: (sessionId: string, message: Message) => void;
    setMessages: (sessionId: string, messages: Message[]) => void;
    createSession: (title: string) => string;
    setLanguage: (lang: string) => void;
    toggleVoice: () => void;
    setRecording: (recording: boolean) => void;
    setIsSpeaking: (isSpeaking: boolean) => void;
    setVoiceSupported: (supported: boolean) => void;
    setCurrentTranscript: (transcript: string) => void;
    setShowHero: (show: boolean) => void;
    toggleGodMode: () => void;
    updateAgentActivity: (agentId: string, activity: Partial<AgentActivity>) => void;
    setStreamingMessage: (content: string | null) => void;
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
            isSpeaking: false,
            isVoiceSupported: false,
            currentTranscript: '',
            showHero: true,
            showGodMode: true,
            agentActivities: {
                supervisor: { agentId: 'supervisor', agentName: 'Supervisor', status: 'idle', lastActivity: Date.now() },
                healthcare: { agentId: 'healthcare', agentName: 'Healthcare', status: 'idle', lastActivity: Date.now() },
                legal: { agentId: 'legal', agentName: 'Legal', status: 'idle', lastActivity: Date.now() },
                procedure: { agentId: 'procedure', agentName: 'Procedure', status: 'idle', lastActivity: Date.now() },
                rag_expert: { agentId: 'rag_expert', agentName: 'RAG Expert', status: 'idle', lastActivity: Date.now() },
            },
            currentStreamingMessage: null,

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

            setIsSpeaking: (isSpeaking) => set({ isSpeaking }),

            setVoiceSupported: (supported) => set({ isVoiceSupported: supported }),

            setCurrentTranscript: (transcript) => set({ currentTranscript: transcript }),

            setShowHero: (show) => set({ showHero: show }),

            toggleGodMode: () => set((state) => ({ showGodMode: !state.showGodMode })),

            updateAgentActivity: (agentId, activity) =>
                set((state) => ({
                    agentActivities: {
                        ...state.agentActivities,
                        [agentId]: {
                            ...state.agentActivities[agentId],
                            ...activity,
                            lastActivity: Date.now(),
                        }
                    }
                })),

            setStreamingMessage: (content) => set({ currentStreamingMessage: content }),
        }),
        {
            name: 'techsprint-chat-storage',
            partialize: (state) => ({
                userId: state.userId,
                sessions: state.sessions,
                messages: state.messages,
                language: state.language,
                isVoiceEnabled: state.isVoiceEnabled,
                showGodMode: state.showGodMode,
            }),
        }
    )
);
