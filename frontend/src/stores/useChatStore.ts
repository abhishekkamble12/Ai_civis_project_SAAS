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
    type: 'form' | 'flowchart' | 'card' | 'action_plan' | 'risk_meter';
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

// Neural Weave Types
export interface SubNode {
    id: string;
    label: string;
    parentId: string;
    status: 'spawning' | 'active' | 'complete';
    color?: string;
}

export interface SubEdge {
    source: string;
    target: string;
}

// War Room Conflict State
export interface ConflictState {
    isConflicting: boolean;
    agents: string[];
    resolution: string | null;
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
    // Neural Weave State
    subNodes: SubNode[];
    subEdges: SubEdge[];
    // War Room State
    conflictState: ConflictState;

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
    // Neural Weave Actions
    addSubNode: (parentId: string, label: string, color?: string) => void;
    updateSubNodeStatus: (nodeId: string, status: SubNode['status']) => void;
    clearSubNodes: () => void;
    // War Room Actions
    setConflict: (agents: string[], resolution?: string) => void;
    clearConflict: () => void;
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
            // Neural Weave Initial State
            subNodes: [],
            subEdges: [],
            // War Room Initial State
            conflictState: { isConflicting: false, agents: [], resolution: null },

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

            // Neural Weave Actions
            addSubNode: (parentId, label, color) => {
                const id = `sub-${Date.now()}-${Math.random().toString(36).substring(7)}`;
                set((state) => ({
                    subNodes: [...state.subNodes, { id, label, parentId, status: 'spawning', color }],
                    subEdges: [...state.subEdges, { source: parentId, target: id }],
                }));
                // Auto-transition to 'active' after spawn animation
                setTimeout(() => {
                    set((state) => ({
                        subNodes: state.subNodes.map((n) =>
                            n.id === id ? { ...n, status: 'active' } : n
                        ),
                    }));
                }, 500);
            },

            updateSubNodeStatus: (nodeId, status) =>
                set((state) => ({
                    subNodes: state.subNodes.map((n) =>
                        n.id === nodeId ? { ...n, status } : n
                    ),
                })),

            clearSubNodes: () => set({ subNodes: [], subEdges: [] }),

            // War Room Actions
            setConflict: (agents, resolution) =>
                set({ conflictState: { isConflicting: true, agents, resolution: resolution || null } }),

            clearConflict: () =>
                set({ conflictState: { isConflicting: false, agents: [], resolution: null } }),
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
