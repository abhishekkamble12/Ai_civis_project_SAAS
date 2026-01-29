# Techsprint Hackathon Frontend - Complete Implementation

## 🎯 Overview

A visually spectacular, animation-rich React TypeScript frontend designed to win major 2026 AI hackathons. The UI delivers multiple "holy shit" moments in the first 30 seconds with immersive animations, real-time agent visualization, and voice-first interactions.

## ✨ Key Features

### 1. Landing Hero (0-5s Experience)
- **Animated Particle Field**: India-themed particles using @tsparticles/react
- **Agent Avatars**: Four agent icons (Healthcare, Legal, Procedure, RAG Expert) with idle pulse animations
- **Floating Mic Button**: Large center-bottom button with live waveform ring
- **Auto-permission Request**: Automatically requests mic permission on load
- **Smooth Transition**: Framer Motion transition to main chat interface

### 2. Main Chat Interface
- **Split-screen Layout**: 70/30 desktop, full chat with swipeable sidebar on mobile
- **Top Bar**: Logo, God Mode toggle, language selector (flags), voice on/off toggle
- **Chat Panel**:
  - Message bubbles with glassmorphism
  - Agent avatars and badges
  - Streaming text with typing animation
  - Dynamic UI injection (forms, flowcharts, action plans)
- **Input Bar**: Text input, send button, prominent mic button with live waveform

### 3. God Mode Dashboard (The Wow Factor)
- **React Flow Graph**: Real-time agent deliberation visualization
- **Live Updates**: Nodes light up with neon glow, edges animate, thought bubbles stream
- **Activity Log**: Mini-log panel showing routing decisions and tool calls
- **Custom Nodes**: Each agent has unique color and icon

### 4. Voice Experience
- **Native Web Speech API**: STT + TTS with multi-language support
- **Waveform Visualization**: Live waveform bars during recording/speaking
- **Multi-voice**: Different voices per agent
- **Language Auto-detection**: Supports en-IN, hi-IN, and 7+ Indian languages

### 5. Dynamic Component Injection
- **Forms**: Interactive eligibility forms with React Hook Form
- **Flowcharts**: Step-by-step process visualization
- **Action Plans**: Card-based action items
- **Real-time Rendering**: Components appear inline in chat messages

## 📁 Project Structure

```
frontend/src/
├── components/
│   ├── Hero/
│   │   ├── LandingHero.tsx       # Main hero screen
│   │   ├── Particles.tsx         # Particle background
│   │   └── AgentAvatars.tsx      # Agent icon row
│   ├── Chat/
│   │   ├── ChatBubble.tsx        # Message bubbles with dynamic components
│   │   ├── InputBar.tsx          # Input with waveform
│   │   ├── TopBar.tsx            # Top controls
│   │   └── Sidebar.tsx           # Session sidebar
│   ├── GodMode/
│   │   └── GodModeDashboard.tsx  # React Flow agent graph
│   ├── Voice/
│   │   └── VoiceWaveform.tsx     # Live waveform visualization
│   └── Dynamic/
│       ├── DynamicForm.tsx       # Interactive forms
│       ├── DynamicFlowchart.tsx  # Process flowcharts
│       └── DynamicCard.tsx       # Action plan cards
├── hooks/
│   ├── useChat.ts                # Chat API integration
│   └── useVoice.ts               # Voice STT/TTS
├── stores/
│   └── useChatStore.ts           # Zustand state with persistence
├── lib/
│   ├── api.ts                    # API client with streaming support
│   └── utils.ts                  # Utilities
├── pages/
│   └── Chat.tsx                  # Main chat page
└── App.tsx                       # Root with hero/chat routing
```

## 🎨 Design System

### Colors
- **Primary**: Saffron (#FF9933), Green (#138808), Blue (#000080)
- **Background**: Deep navy (#0F172A) with glassmorphism
- **Agents**: Teal (Healthcare), Amber (Legal), Violet (Procedure), Cyan (RAG)

### Animations
- **Framer Motion**: All transitions, entrances, and interactions
- **Staggered Children**: Sequential animations for lists
- **Pulse Effects**: Agent activation indicators
- **Scale Transforms**: Interactive button feedback

## 🚀 Getting Started

### Install Dependencies
```bash
cd frontend
npm install
```

### Development
```bash
npm run dev
```

### Build
```bash
npm run build
```

## 🔌 API Integration

The frontend expects a FastAPI backend at `http://localhost:8000` with:

- `POST /v1/chat` - Standard chat endpoint
- `POST /v1/chat/stream` - Streaming endpoint (optional, for real-time updates)
- `GET /v1/history` - Chat history

### Request Format
```typescript
{
  user_id: string;
  session_id: string;
  message: string;
  user_language?: string; // "English", "Hindi", etc.
}
```

### Response Format
```typescript
{
  session_id: string;
  reply: string;
  routed_agent: 'healthcare' | 'legal' | 'procedure' | 'rag_expert' | null;
  dynamic_components?: Array<{
    type: 'form' | 'flowchart' | 'card' | 'action_plan';
    data: any;
  }>;
}
```

## 🎬 Demo Flow

1. **0-3s**: Hero screen with particles, agent avatars, mic button
2. **3s**: Auto-request mic permission (or manual click)
3. **3-5s**: Transition to chat interface
4. **User speaks**: God Mode dashboard explodes with activity
5. **Agents light up**: Real-time visualization of agent routing
6. **Response streams**: Text appears with typing animation
7. **Dynamic UI**: Forms/flowcharts render inline
8. **Voice speaks**: TTS with agent-specific voices

## 🏆 Hackathon Winning Features

- ✅ **Visual Impact**: Particle effects, glassmorphism, neon glows
- ✅ **Real-time Visualization**: God Mode dashboard shows agent thinking
- ✅ **Voice-first**: Native Web Speech API with waveform
- ✅ **Multi-language**: 9+ Indian languages supported
- ✅ **Dynamic UI**: Agents inject interactive components
- ✅ **Smooth Animations**: Framer Motion everywhere
- ✅ **Mobile-ready**: Responsive design for vertical demos
- ✅ **Persistent State**: Zustand with localStorage

## 📝 Notes

- React Flow uses `@xyflow/react` (modern version)
- Particles use `@tsparticles/react` with slim bundle
- All animations use Framer Motion for consistency
- Voice uses native Web Speech API (no external services)
- State persists across sessions using Zustand middleware

## 🐛 Troubleshooting

### Voice not working?
- Check browser support (Chrome/Edge recommended)
- Ensure microphone permission is granted
- Check browser console for errors

### React Flow not rendering?
- Ensure `@xyflow/react` is installed
- Check that CSS is imported: `@xyflow/react/dist/style.css`

### Particles not showing?
- Check that `@tsparticles/slim` is installed
- Verify particles are initialized in `Particles.tsx`

## 🎯 Next Steps

1. Connect to your FastAPI backend
2. Implement WebSocket for real-time God Mode updates
3. Add more dynamic component types
4. Enhance mobile swipe gestures
5. Add sound effects for agent switches

---

Built for hackathon excellence. Good luck! 🚀
