import { useCallback, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ReactFlow, Background, Controls, MiniMap, useNodesState, useEdgesState, addEdge, Handle, Position } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { useChatStore } from '../../stores/useChatStore';
import { HeartPulse, Scale, BookOpen, Search, Brain, Zap } from 'lucide-react';
import { cn } from '../../lib/utils';

// Local lightweight types for compatibility with different react-flow builds
interface RFNode {
    id: string;
    type?: string;
    position: { x: number; y: number };
    data: any;
}

interface RFEdge {
    id: string;
    source: string;
    target: string;
    type?: string;
    animated?: boolean;
    markerEnd?: any;
    style?: any;
}

// Define Connection type locally for @xyflow/react v12+
interface Connection {
    source: string;
    target: string;
    sourceHandle?: string | null;
    targetHandle?: string | null;
}

const agentConfig = {
    supervisor: {
        icon: Brain,
        color: '#FF9933',
        bgColor: 'bg-primary-saffron/20',
        borderColor: 'border-primary-saffron/50',
        glowColor: 'shadow-primary-saffron/50',
    },
    healthcare: {
        icon: HeartPulse,
        color: '#14B8A6',
        bgColor: 'bg-teal-500/20',
        borderColor: 'border-teal-500/50',
        glowColor: 'shadow-teal-500/50',
    },
    legal: {
        icon: Scale,
        color: '#F59E0B',
        bgColor: 'bg-amber-500/20',
        borderColor: 'border-amber-500/50',
        glowColor: 'shadow-amber-500/50',
    },
    procedure: {
        icon: BookOpen,
        color: '#8B5CF6',
        bgColor: 'bg-violet-500/20',
        borderColor: 'border-violet-500/50',
        glowColor: 'shadow-violet-500/50',
    },
    rag_expert: {
        icon: Search,
        color: '#06B6D4',
        bgColor: 'bg-cyan-500/20',
        borderColor: 'border-cyan-500/50',
        glowColor: 'shadow-cyan-500/50',
    },
};

const initialNodes: RFNode[] = [
    {
        id: 'supervisor',
        type: 'custom',
        position: { x: 250, y: 100 },
        data: { label: 'Supervisor', agentId: 'supervisor', status: 'idle' },
    },
    {
        id: 'healthcare',
        type: 'custom',
        position: { x: 50, y: 250 },
        data: { label: 'Healthcare', agentId: 'healthcare', status: 'idle' },
    },
    {
        id: 'legal',
        type: 'custom',
        position: { x: 250, y: 300 },
        data: { label: 'Legal', agentId: 'legal', status: 'idle' },
    },
    {
        id: 'procedure',
        type: 'custom',
        position: { x: 450, y: 300 },
        data: { label: 'Procedure', agentId: 'procedure', status: 'idle' },
    },
    {
        id: 'rag_expert',
        type: 'custom',
        position: { x: 250, y: 400 },
        data: { label: 'RAG Expert', agentId: 'rag_expert', status: 'idle' },
    },
];

const initialEdges: RFEdge[] = [
    {
        id: 'supervisor-healthcare',
        source: 'supervisor',
        target: 'healthcare',
        type: 'smoothstep',
        animated: false,
        markerEnd: { type: 'arrowclosed' },
    },
    {
        id: 'supervisor-legal',
        source: 'supervisor',
        target: 'legal',
        type: 'smoothstep',
        animated: false,
        markerEnd: { type: 'arrowclosed' },
    },
    {
        id: 'supervisor-procedure',
        source: 'supervisor',
        target: 'procedure',
        type: 'smoothstep',
        animated: false,
        markerEnd: { type: 'arrowclosed' },
    },
    {
        id: 'supervisor-rag',
        source: 'supervisor',
        target: 'rag_expert',
        type: 'smoothstep',
        animated: false,
        markerEnd: { type: 'arrowclosed' },
    },
];

const CustomNode = ({ data }: { data: any }) => {
    const { agentActivities } = useChatStore();
    const activity = agentActivities[data.agentId] || { status: 'idle' };
    const config = agentConfig[data.agentId as keyof typeof agentConfig] || agentConfig.supervisor;
    const Icon = config.icon;

    const isActive = activity.status === 'active' || activity.status === 'thinking' || activity.status === 'responding';

    return (
        <div className="relative group perspective-1000">
            {/* Thought Bubble - Shows when active/thinking */}
            <AnimatePresence>
                {activity.status !== 'idle' && activity.thought && (
                    <motion.div
                        initial={{ opacity: 0, scale: 0.8, y: 10, rotateX: -10 }}
                        animate={{ opacity: 1, scale: 1, y: -15, rotateX: 0 }}
                        exit={{ opacity: 0, scale: 0.8, y: 0 }}
                        transition={{ type: "spring", stiffness: 300, damping: 20 }}
                        className="absolute -top-20 left-1/2 -translate-x-1/2 w-56 z-50 pointer-events-none"
                    >
                        <div className={cn(
                            "bg-slate-900/90 backdrop-blur-md border text-xs p-3 rounded-xl shadow-2xl relative",
                            config.borderColor,
                            "text-white shadow-lg shadow-black/50"
                        )}>
                            <p className="line-clamp-2 font-medium leading-relaxed">{activity.thought}</p>
                            {/* Arrow */}
                            <div className={cn(
                                "absolute bottom-[-6px] left-1/2 -translate-x-1/2 w-3 h-3 bg-slate-900/90 border-b border-r rotate-45",
                                config.borderColor
                            )} />
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            <motion.div
                animate={{
                    scale: isActive ? 1.05 : 1,
                    y: isActive ? -5 : 0,
                    boxShadow: isActive
                        ? [`0 0 20px ${config.color}40`, `0 0 40px ${config.color}60`, `0 0 20px ${config.color}40`]
                        : '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
                }}
                transition={{
                    duration: 2, // Slower breath
                    repeat: isActive ? Infinity : 0,
                    ease: "easeInOut",
                }}
                className={cn(
                    'px-5 py-4 rounded-xl border border-white/10 backdrop-blur-md transition-all relative min-w-[160px] z-10 overflow-visible',
                    isActive ? "bg-slate-900/80" : "bg-slate-900/40",
                    isActive && config.borderColor
                )}
            >
                {/* Ripple Effect for Active/Thinking State */}
                {(activity.status === 'active' || activity.status === 'thinking') && (
                    <>
                        <motion.div
                            animate={{ scale: [1, 2], opacity: [0.6, 0] }}
                            transition={{ duration: 1.5, repeat: Infinity, ease: "easeOut" }}
                            className={cn("absolute inset-0 rounded-xl z-[-1]", config.bgColor, "border", config.borderColor)}
                        />
                        <motion.div
                            animate={{ scale: [1, 2.8], opacity: [0.3, 0] }}
                            transition={{ duration: 1.5, repeat: Infinity, ease: "easeOut", delay: 0.4 }}
                            className={cn("absolute inset-0 rounded-xl z-[-2]", config.bgColor)}
                        />
                    </>
                )}

                {/* Input Handle */}
                <Handle
                    type="target"
                    position={Position.Top}
                    className="!w-3 !h-3 !bg-slate-800 !border-2 !border-slate-500 rounded-full"
                />

                <div className="flex items-center gap-3">
                    <div className={cn("p-2 rounded-lg bg-white/5", isActive && config.bgColor)}>
                        <Icon size={24} style={{ color: config.color, filter: isActive ? `drop-shadow(0 0 8px ${config.color})` : 'none' }} />
                    </div>

                    <div className="flex flex-col">
                        <span className={cn("text-sm font-bold transition-colors", isActive ? "text-white" : "text-slate-300")}>{data.label}</span>
                        {activity.status !== 'idle' && (
                            <motion.span
                                initial={{ opacity: 0, x: -5 }}
                                animate={{ opacity: 1, x: 0 }}
                                className={cn(
                                    "text-[10px] font-bold uppercase tracking-wider",
                                    isActive ? "text-white" : "text-slate-400"
                                )}
                                style={{ color: isActive ? config.color : undefined }}
                            >
                                {activity.status}
                            </motion.span>
                        )}
                    </div>

                    {isActive && (
                        <motion.div
                            animate={{ rotate: 360, scale: [1, 1.2, 1] }}
                            transition={{
                                rotate: { duration: 3, repeat: Infinity, ease: 'linear' },
                                scale: { duration: 1.5, repeat: Infinity }
                            }}
                            className="ml-auto"
                        >
                            <Zap size={16} style={{ color: config.color, filter: `drop-shadow(0 0 5px ${config.color})` }} />
                        </motion.div>
                    )}
                </div>

                {/* Output Handle */}
                <Handle
                    type="source"
                    position={Position.Bottom}
                    className="!w-3 !h-3 !bg-slate-800 !border-2 !border-slate-500 rounded-full"
                />
            </motion.div>
        </div>
    );
};

const nodeTypes = {
    custom: CustomNode,
};

const GodModeDashboard = () => {
    const { showGodMode, agentActivities } = useChatStore();
    const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

    // Update nodes based on agent activities
    useEffect(() => {
        setNodes((nds) =>
            nds.map((node) => {
                const activity = agentActivities[node.data.agentId as string];
                return {
                    ...node,
                    data: {
                        ...node.data,
                        status: activity?.status || 'idle',
                        thought: activity?.thought, // Pass thought to node for bubble
                    },
                };
            })
        );
    }, [agentActivities, setNodes]);

    // Update edges to animate when agents are active
    useEffect(() => {
        setEdges((eds) =>
            eds.map((edge) => {
                const sourceActivity = agentActivities[edge.source];
                const targetActivity = agentActivities[edge.target];
                const isActive =
                    sourceActivity?.status === 'active' ||
                    targetActivity?.status === 'active' ||
                    targetActivity?.status === 'thinking';

                return {
                    ...edge,
                    animated: isActive,
                    style: {
                        ...edge.style,
                        stroke: isActive ? agentConfig[edge.target as keyof typeof agentConfig]?.color : '#666',
                        strokeWidth: isActive ? 3 : 1,
                    },
                };
            })
        );
    }, [agentActivities, setEdges]);

    const onConnect = useCallback(
        (params: Connection) => setEdges((eds) => addEdge(params as any, eds)),
        [setEdges]
    );

    if (!showGodMode) return null;

    return (
        <AnimatePresence>
            <motion.div
                initial={{ x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: '100%', opacity: 0 }}
                transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                className="h-full w-full glass-premium border-l border-white/10"
            >
                <div className="h-full flex flex-col">
                    {/* Header */}
                    <div className="p-4 border-b border-white/10">
                        <div className="flex items-center gap-2 mb-2">
                            <Brain className="text-primary-saffron" size={20} />
                            <h3 className="text-lg font-bold text-white">God Mode</h3>
                        </div>
                        <p className="text-xs text-slate-400">Real-time agent deliberation</p>
                    </div>

                    {/* React Flow Graph */}
                    <div className="flex-1 relative">
                        <ReactFlow
                            nodes={nodes}
                            edges={edges}
                            onNodesChange={onNodesChange}
                            onEdgesChange={onEdgesChange}
                            onConnect={onConnect}
                            nodeTypes={nodeTypes}
                            fitView
                            className="bg-slate-950/50"
                        >
                            <Background color="#333" gap={16} />
                            <Controls className="bg-slate-800/50 border-white/10" />
                            <MiniMap
                                className="bg-slate-800/50 border-white/10"
                                nodeColor={(node) => {
                                    const agentId = node.data?.agentId as string;
                                    const activity = agentActivities[agentId];
                                    if (activity?.status === 'active') return agentConfig[agentId as keyof typeof agentConfig]?.color || '#666';
                                    return '#666';
                                }}
                            />
                        </ReactFlow>
                    </div>

                    {/* Activity Log */}
                    <div className="p-4 border-t border-white/10 max-h-32 overflow-y-auto">
                        <h4 className="text-xs font-bold text-slate-400 mb-2 uppercase tracking-wider">Activity Log</h4>
                        <div className="space-y-1">
                            {Object.values(agentActivities)
                                .filter((a) => a.status !== 'idle')
                                .slice(-5)
                                .map((activity, idx) => (
                                    <motion.div
                                        key={activity.agentId + idx}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        className="text-xs text-slate-300 flex items-center gap-2"
                                    >
                                        <span className="text-slate-500">{activity.agentName}:</span>
                                        <span className="text-slate-400">{activity.status}</span>
                                        {activity.thought && (
                                            <span className="text-slate-500 italic">- {activity.thought}</span>
                                        )}
                                    </motion.div>
                                ))}
                        </div>
                    </div>
                </div>
            </motion.div>
        </AnimatePresence>
    );
};

export default GodModeDashboard;
