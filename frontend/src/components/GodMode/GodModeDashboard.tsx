import { useCallback, useEffect, useMemo, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ForceGraph2D from 'react-force-graph-2d';
import type { ForceGraphMethods, NodeObject, LinkObject } from 'react-force-graph-2d';
import { useChatStore } from '../../stores/useChatStore';
import { Brain, Zap, AlertTriangle } from 'lucide-react';

// Agent configuration for colors and labels
const agentConfig: Record<string, { color: string; label: string }> = {
    supervisor: { color: '#FF9933', label: 'Supervisor' },
    healthcare: { color: '#14B8A6', label: 'Healthcare' },
    legal: { color: '#F59E0B', label: 'Legal' },
    procedure: { color: '#8B5CF6', label: 'Procedure' },
    rag_expert: { color: '#06B6D4', label: 'RAG Expert' },
};

// Base nodes for the core agents
const baseNodes = [
    { id: 'supervisor', label: 'Supervisor', isCore: true },
    { id: 'healthcare', label: 'Healthcare', isCore: true },
    { id: 'legal', label: 'Legal', isCore: true },
    { id: 'procedure', label: 'Procedure', isCore: true },
    { id: 'rag_expert', label: 'RAG Expert', isCore: true },
];

// Base edges connecting supervisor to all agents
const baseEdges = [
    { source: 'supervisor', target: 'healthcare' },
    { source: 'supervisor', target: 'legal' },
    { source: 'supervisor', target: 'procedure' },
    { source: 'supervisor', target: 'rag_expert' },
];

interface GraphNode extends NodeObject {
    id: string;
    label: string;
    isCore?: boolean;
    status?: 'idle' | 'thinking' | 'active' | 'responding' | 'spawning' | 'complete';
    color?: string;
    thought?: string;
}

interface GraphLink extends LinkObject {
    source: string | GraphNode;
    target: string | GraphNode;
}

const GodModeDashboard = () => {
    const { showGodMode, agentActivities, subNodes, subEdges, conflictState } = useChatStore();
    const graphRef = useRef<ForceGraphMethods<GraphNode, GraphLink>>(undefined);
    const containerRef = useRef<HTMLDivElement>(null);

    // Build nodes combining base + dynamic sub-nodes
    const graphNodes: GraphNode[] = useMemo(() => {
        const coreNodes = baseNodes.map((node) => {
            const activity = agentActivities[node.id];
            return {
                ...node,
                status: activity?.status || 'idle',
                thought: activity?.thought,
                color: agentConfig[node.id]?.color || '#666',
            };
        });

        const dynamicNodes = subNodes.map((sub) => ({
            id: sub.id,
            label: sub.label,
            isCore: false,
            status: sub.status,
            color: sub.color || agentConfig[sub.parentId]?.color || '#888',
        }));

        return [...coreNodes, ...dynamicNodes];
    }, [agentActivities, subNodes]);

    // Build links combining base + dynamic sub-edges
    const graphLinks: GraphLink[] = useMemo(() => {
        const coreLinks = baseEdges.map((edge) => ({ ...edge }));
        const dynamicLinks = subEdges.map((edge) => ({ source: edge.source, target: edge.target }));
        return [...coreLinks, ...dynamicLinks];
    }, [subEdges]);

    // Canvas node paint function
    const paintNode = useCallback(
        (node: GraphNode, ctx: CanvasRenderingContext2D, globalScale: number) => {
            const label = node.label || '';
            const isActive = node.status === 'active' || node.status === 'thinking' || node.status === 'responding';
            const isSpawning = node.status === 'spawning';
            const isConflicting = conflictState.isConflicting && conflictState.agents.includes(node.id);
            const nodeColor = node.color || '#666';
            const radius = node.isCore ? 18 : 12;
            
            // If node coordinates are not numbers yet (simulation not initialized) skip drawing
            if (!Number.isFinite(node.x as number) || !Number.isFinite(node.y as number)) {
                return;
            }

            // Glow effect for active/conflicting nodes
            if (isActive || isConflicting) {
                ctx.beginPath();
                const glowRadius = radius + 8;
                const gradient = ctx.createRadialGradient(
                    node.x!, node.y!, radius,
                    node.x!, node.y!, glowRadius
                );
                gradient.addColorStop(0, isConflicting ? 'rgba(239, 68, 68, 0.6)' : `${nodeColor}66`);
                gradient.addColorStop(1, 'rgba(0, 0, 0, 0)');
                ctx.arc(node.x!, node.y!, glowRadius, 0, 2 * Math.PI);
                ctx.fillStyle = gradient;
                ctx.fill();
            }

            // Pulsing ring for thinking/spawning
            if (node.status === 'thinking' || isSpawning) {
                const time = Date.now() / 500;
                const pulseScale = 1 + 0.3 * Math.sin(time);
                ctx.beginPath();
                ctx.arc(node.x!, node.y!, radius * pulseScale + 5, 0, 2 * Math.PI);
                ctx.strokeStyle = `${nodeColor}88`;
                ctx.lineWidth = 2;
                ctx.stroke();
            }

            // Main node circle
            ctx.beginPath();
            ctx.arc(node.x!, node.y!, radius, 0, 2 * Math.PI);
            const fillGradient = ctx.createRadialGradient(
                node.x! - radius / 3, node.y! - radius / 3, 0,
                node.x!, node.y!, radius
            );
            fillGradient.addColorStop(0, nodeColor);
            fillGradient.addColorStop(1, isConflicting ? '#EF4444' : `${nodeColor}CC`);
            ctx.fillStyle = fillGradient;
            ctx.fill();

            // Border
            ctx.strokeStyle = isActive ? '#FFF' : isConflicting ? '#EF4444' : '#333';
            ctx.lineWidth = isActive || isConflicting ? 2 : 1;
            ctx.stroke();

            // Label
            const fontSize = node.isCore ? 10 / globalScale : 8 / globalScale;
            ctx.font = `bold ${fontSize}px Inter, sans-serif`;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillStyle = '#FFF';
            ctx.fillText(label.substring(0, 12), node.x!, node.y! + radius + 10);

            // Status indicator
            if (isActive) {
                ctx.font = `${6 / globalScale}px Inter, sans-serif`;
                ctx.fillStyle = nodeColor;
                ctx.fillText('● ACTIVE', node.x!, node.y! + radius + 18);
            }
        },
        [conflictState]
    );

    // Link paint with particles
    const paintLink = useCallback(
        (link: GraphLink, ctx: CanvasRenderingContext2D) => {
            const sourceNode = link.source as GraphNode;
            const targetNode = link.target as GraphNode;

            if (!sourceNode.x || !targetNode.x) return;

            const isActive =
                agentActivities[sourceNode.id]?.status === 'active' ||
                agentActivities[targetNode.id]?.status === 'active';

            const isConflictLink =
                conflictState.isConflicting &&
                conflictState.agents.includes(sourceNode.id) &&
                conflictState.agents.includes(targetNode.id);

            ctx.beginPath();
            ctx.moveTo(sourceNode.x!, sourceNode.y!);
            ctx.lineTo(targetNode.x!, targetNode.y!);
            ctx.strokeStyle = isConflictLink ? '#EF4444' : isActive ? agentConfig[targetNode.id]?.color || '#666' : '#333';
            ctx.lineWidth = isActive || isConflictLink ? 2 : 0.5;
            ctx.stroke();

            // Animated particle on active links
            if (isActive) {
                const time = (Date.now() % 2000) / 2000;
                const px = sourceNode.x! + (targetNode.x! - sourceNode.x!) * time;
                const py = sourceNode.y! + (targetNode.y! - sourceNode.y!) * time;
                ctx.beginPath();
                ctx.arc(px, py, 3, 0, 2 * Math.PI);
                ctx.fillStyle = agentConfig[targetNode.id]?.color || '#FFF';
                ctx.fill();
            }

            // Lightning bolt for conflict
            if (isConflictLink) {
                const midX = (sourceNode.x! + targetNode.x!) / 2;
                const midY = (sourceNode.y! + targetNode.y!) / 2;
                ctx.font = 'bold 14px sans-serif';
                ctx.fillStyle = '#EF4444';
                ctx.textAlign = 'center';
                ctx.fillText('⚡', midX, midY);
            }
        },
        [agentActivities, conflictState]
    );

    // Re-center on mount
    useEffect(() => {
        if (graphRef.current) {
            setTimeout(() => {
                graphRef.current?.zoomToFit(400, 50);
            }, 500);
        }
    }, [showGodMode]);

    if (!showGodMode) return null;

    return (
        <AnimatePresence>
            <motion.div
                initial={{ x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: '100%', opacity: 0 }}
                transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                className="h-full w-full glass-premium border-l border-white/10 flex flex-col"
            >
                {/* Header */}
                <div className="p-4 border-b border-white/10">
                    <div className="flex items-center gap-2 mb-1">
                        <Brain className="text-primary-saffron" size={20} />
                        <h3 className="text-lg font-bold text-white">Neural Weave</h3>
                        {conflictState.isConflicting && (
                            <motion.div
                                animate={{ scale: [1, 1.2, 1] }}
                                transition={{ duration: 0.5, repeat: Infinity }}
                                className="ml-auto flex items-center gap-1.5 text-red-400 text-xs font-bold"
                            >
                                <AlertTriangle size={14} />
                                CONFLICT
                            </motion.div>
                        )}
                    </div>
                    <p className="text-xs text-slate-400">Real-time agent reasoning visualization</p>
                </div>

                {/* Force Graph */}
                <div ref={containerRef} className="flex-1 relative bg-slate-950/80">
                    <ForceGraph2D
                        ref={graphRef}
                        graphData={{ nodes: graphNodes, links: graphLinks }}
                        nodeCanvasObject={paintNode}
                        linkCanvasObject={paintLink}
                        nodeRelSize={6}
                        linkDirectionalArrowLength={4}
                        linkDirectionalArrowRelPos={1}
                        cooldownTicks={100}
                        d3AlphaDecay={0.02}
                        d3VelocityDecay={0.3}
                        enableNodeDrag={true}
                        enableZoomInteraction={true}
                        backgroundColor="transparent"
                    />

                    {/* Scanline Overlay */}
                    <div className="absolute inset-0 pointer-events-none scanline-overlay opacity-10" />
                </div>

                {/* Activity Log */}
                <div className="p-3 border-t border-white/10 max-h-28 overflow-y-auto custom-scrollbar bg-slate-950/50">
                    <h4 className="text-xs font-bold text-slate-500 mb-2 uppercase tracking-wider flex items-center gap-1.5">
                        <Zap size={12} /> Activity Stream
                    </h4>
                    <div className="space-y-1">
                        {Object.values(agentActivities)
                            .filter((a) => a.status !== 'idle')
                            .slice(-5)
                            .map((activity) => (
                                <motion.div
                                    key={activity.agentId + activity.lastActivity}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    className="text-xs text-slate-300 flex items-center gap-2"
                                >
                                    <span
                                        className="w-2 h-2 rounded-full animate-pulse"
                                        style={{ backgroundColor: agentConfig[activity.agentId]?.color }}
                                    />
                                    <span className="font-medium" style={{ color: agentConfig[activity.agentId]?.color }}>
                                        {activity.agentName}
                                    </span>
                                    <span className="text-slate-500">→</span>
                                    <span className="text-slate-400 truncate">{activity.thought || activity.status}</span>
                                </motion.div>
                            ))}
                        {Object.values(agentActivities).filter((a) => a.status !== 'idle').length === 0 && (
                            <p className="text-xs text-slate-600 italic">Agents idle. Waiting for input...</p>
                        )}
                    </div>
                </div>
            </motion.div>
        </AnimatePresence>
    );
};

export default GodModeDashboard;
