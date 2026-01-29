import { useEffect } from 'react';
import { useChatStore } from './stores/useChatStore';
import Chat from './pages/Chat';
import Sidebar from './components/Chat/Sidebar';
import { Toaster } from 'sonner';
import gsap from 'gsap';

function App() {
  const { activeSessionId, createSession } = useChatStore();

  useEffect(() => {
    // Initial entrance animation
    gsap.fromTo('.app-container',
      { opacity: 0 },
      { opacity: 1, duration: 1.2, ease: 'power2.out' }
    );

    // Create initial session if none exists
    if (!activeSessionId) {
      createSession('New Consultation');
    }
  }, [activeSessionId, createSession]);

  return (
    <div className="app-container h-screen w-full flex bg-background-indigo overflow-hidden selection:bg-primary-saffron/30">
      <Sidebar />
      <main className="flex-1 relative bg-transparent overflow-hidden">
        {/* Cosmic Background Background Elements */}
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          <div className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] rounded-full bg-primary-violet/20 blur-[120px] animate-pulse" />
          <div className="absolute bottom-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-primary-blue/20 blur-[120px] animate-pulse" style={{ animationDelay: '2s' }} />
        </div>

        <Chat />
      </main>
      <Toaster position="top-right" theme="dark" richColors />
    </div>
  );
}

export default App;
