import React, { useMemo, useRef, useState } from 'react';
import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  SimulationLinkDatum,
  SimulationNodeDatum
} from 'd3-force';
import { ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';
import { EvidenceData, GraphNode, PropagationGraphResponse } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface PropagationGraphPageProps {
  graphData: PropagationGraphResponse | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

interface ForceNode extends SimulationNodeDatum {
  id: string;
  data: GraphNode;
  x: number;
  y: number;
}

interface ForceLink extends SimulationLinkDatum<ForceNode> {
  source: string | ForceNode;
  target: string | ForceNode;
  relationship_type: string;
}

const NODE_COLORS: Record<string, string> = {
  CRITICAL: '#e11d48',
  HIGH: '#f43f5e',
  MEDIUM: '#f59e0b',
  LOW: '#10b981',
};

export const PropagationGraphPage: React.FC<PropagationGraphPageProps> = ({
  graphData,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  const [selectedNodeId, setSelectedNodeId] = useState<string>('');
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const dragRef = useRef<{ active: boolean; startX: number; startY: number; origX: number; origY: number }>({
    active: false,
    startX: 0,
    startY: 0,
    origX: 0,
    origY: 0,
  });

  const visibleNodes = useMemo<GraphNode[]>(() => {
    if (!graphData) return [];
    return [...graphData.nodes]
      .sort((a, b) => b.direct_dependents_count + b.risk_score * 0.1 - (a.direct_dependents_count + a.risk_score * 0.1))
      .slice(0, 28);
  }, [graphData]);

  const layoutPositions = useMemo(() => {
    const posMap = new Map<string, { x: number; y: number }>();
    if (visibleNodes.length === 0 || !graphData) {
      return posMap;
    }

    const nodeIdSet = new Set(visibleNodes.map((n) => n.id));
    const simNodes: ForceNode[] = visibleNodes.map((n, idx) => ({
      id: n.id,
      data: n,
      x: 340 + Math.cos(idx) * 120,
      y: 230 + Math.sin(idx) * 120,
    }));

    const simLinks: ForceLink[] = graphData.edges
      .filter((e) => nodeIdSet.has(e.source) && nodeIdSet.has(e.target) && e.source !== e.target)
      .map((e) => ({
        source: e.source,
        target: e.target,
        relationship_type: e.relationship_type,
      }));

    const sim = forceSimulation<ForceNode>(simNodes)
      .force('link', forceLink<ForceNode, ForceLink>(simLinks).id((d) => d.id).distance(95))
      .force('charge', forceManyBody().strength(-240))
      .force('center', forceCenter(340, 230))
      .force('collide', forceCollide(28))
      .stop();

    for (let i = 0; i < 160; i++) {
      sim.tick();
    }

    for (const n of simNodes) {
      posMap.set(n.id, {
        x: Math.max(40, Math.min(640, Math.round(n.x))),
        y: Math.max(40, Math.min(420, Math.round(n.y))),
      });
    }
    return posMap;
  }, [visibleNodes, graphData]);

  if (isLoading) return <PageSkeleton cards={2} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!graphData || graphData.nodes.length === 0) {
    return (
      <EmptyState
        title="No propagation graph data available"
        description="Analyze a repository with source modules to inspect dependency propagation and blast radius."
      />
    );
  }

  const activeNode = graphData.nodes.find((n) => n.id === selectedNodeId) || graphData.nodes[0];
  const blastSummary =
    graphData.blast_radius_summary.find((b) => b.target_file === activeNode?.path) ||
    graphData.blast_radius_summary[0];

  const directDependents = graphData.edges
    .filter((e) => e.target === activeNode?.id)
    .map((e) => ({ source: e.source, type: e.relationship_type, evidence: e.evidence }));

  const directDependencies = graphData.edges
    .filter((e) => e.source === activeNode?.id)
    .map((e) => ({ target: e.target, type: e.relationship_type, evidence: e.evidence }));

  const connectedIds = new Set<string>([
    activeNode.id,
    ...directDependents.map((d) => d.source),
    ...directDependencies.map((d) => d.target),
  ]);

  const visibleEdges = graphData.edges.filter(
    (e) => layoutPositions.has(e.source) && layoutPositions.has(e.target)
  );

  const handleZoomIn = () => setZoom((z) => Math.min(2.4, Number((z + 0.2).toFixed(2))));
  const handleZoomOut = () => setZoom((z) => Math.max(0.5, Number((z - 0.2).toFixed(2))));
  const handleResetView = () => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if ((e.target as Element).closest('[data-graph-node="true"]')) return;
    dragRef.current = {
      active: true,
      startX: e.clientX,
      startY: e.clientY,
      origX: pan.x,
      origY: pan.y,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!dragRef.current.active) return;
    setPan({
      x: dragRef.current.origX + (e.clientX - dragRef.current.startX),
      y: dragRef.current.origY + (e.clientY - dragRef.current.startY),
    });
  };

  const handlePointerUp = () => {
    dragRef.current.active = false;
  };

  const handleWheel = (e: React.WheelEvent<SVGSVGElement>) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? 0.12 : -0.12;
    setZoom((z) => Math.max(0.5, Math.min(2.4, Number((z + delta).toFixed(2)))));
  };

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 5: Dependency &amp; Bug Spread</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Risk Propagation Graph &amp; Blast Radius</h1>
          <TermPopover
            term="Blast Radius"
            explanation="Blast radius estimates how many other files import or co-change with a module, showing where a bug or breaking change could ripple downstream."
          />
        </div>
        <p className="page-subtitle">
          See how source files connect. Drag to pan, scroll or use buttons to zoom, and click any node to highlight its direct dependents and dependencies.
        </p>
      </div>

      <div className="card card-subtle card-accent-left" style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)' }}>
        <strong style={{ color: 'var(--color-text-primary)' }}>Propagation Principle:</strong> A component may carry high intrinsic complexity, but if it has zero downstream dependents, its potential propagation impact is strictly <strong>0 (ISOLATED)</strong>.
      </div>

      <section className="card" aria-label="Interactive force-directed dependency graph">
        <div className="flex-between" style={{ marginBottom: '12px' }}>
          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
              Force-Directed Dependency Map (Top {visibleNodes.length} Modules)
            </h2>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              Drag background to pan • Scroll or use controls to zoom ({Math.round(zoom * 100)}%) • Click node to highlight
            </p>
          </div>
          <div className="flex-row">
            <RiskBadge level="LOW" />
            <RiskBadge level="MEDIUM" />
            <RiskBadge level="HIGH" />
            <RiskBadge level="CRITICAL" />
          </div>
        </div>

        <div className="graph-canvas-wrap">
          <div className="graph-toolbar" role="toolbar" aria-label="Graph zoom and pan controls">
            <button
              type="button"
              onClick={handleZoomOut}
              className="btn btn-secondary btn-xs"
              aria-label="Zoom out graph"
              title="Zoom Out"
            >
              <ZoomOut size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={handleResetView}
              className="btn btn-secondary btn-xs"
              aria-label="Reset zoom and pan"
              title="Reset View"
            >
              <RotateCcw size={14} aria-hidden="true" />
              <span>{Math.round(zoom * 100)}%</span>
            </button>
            <button
              type="button"
              onClick={handleZoomIn}
              className="btn btn-secondary btn-xs"
              aria-label="Zoom in graph"
              title="Zoom In"
            >
              <ZoomIn size={14} aria-hidden="true" />
            </button>
          </div>

          <svg
            className="graph-svg"
            viewBox="0 0 680 460"
            role="img"
            aria-label={`Force-directed dependency graph showing ${visibleNodes.length} modules`}
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerLeave={handlePointerUp}
            onWheel={handleWheel}
          >
            <defs>
              <marker id="arrow-dim" viewBox="0 0 10 10" refX="18" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
              </marker>
              <marker id="arrow-active" viewBox="0 0 10 10" refX="18" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
              </marker>
            </defs>

            <g transform={`translate(${340 + pan.x} ${230 + pan.y}) scale(${zoom}) translate(-340 -230)`}>
              {visibleEdges.map((edge, idx) => {
                const src = layoutPositions.get(edge.source);
                const tgt = layoutPositions.get(edge.target);
                if (!src || !tgt) return null;
                const isHighlighted = edge.source === activeNode.id || edge.target === activeNode.id;
                return (
                  <line
                    key={`${edge.source}-${edge.target}-${idx}`}
                    x1={src.x}
                    y1={src.y}
                    x2={tgt.x}
                    y2={tgt.y}
                    stroke={isHighlighted ? '#38bdf8' : '#475569'}
                    strokeWidth={isHighlighted ? 2.2 : 1}
                    strokeOpacity={isHighlighted ? 0.95 : 0.35}
                    strokeDasharray={edge.relationship_type === 'CO_CHANGE' ? '4 3' : undefined}
                    markerEnd={isHighlighted ? 'url(#arrow-active)' : 'url(#arrow-dim)'}
                  />
                );
              })}

              {visibleNodes.map((node) => {
                const pos = layoutPositions.get(node.id);
                if (!pos) return null;
                const isSelected = node.id === activeNode.id;
                const isConnected = connectedIds.has(node.id);
                const fill = NODE_COLORS[node.risk_level] || '#38bdf8';
                const radius = isSelected ? 17 : Math.min(15, 9 + node.direct_dependents_count);

                return (
                  <g
                    key={node.id}
                    data-graph-node="true"
                    transform={`translate(${pos.x}, ${pos.y})`}
                    style={{ cursor: 'pointer', opacity: isConnected ? 1 : 0.28 }}
                    role="button"
                    tabIndex={0}
                    aria-label={`Select module ${node.path}, risk ${node.risk_level} ${node.risk_score}`}
                    aria-pressed={isSelected}
                    onClick={() => setSelectedNodeId(node.id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        setSelectedNodeId(node.id);
                      }
                    }}
                  >
                    {isSelected && (
                      <circle r={radius + 6} fill="none" stroke="#38bdf8" strokeWidth={2.5} />
                    )}
                    <circle r={radius} fill={fill} stroke="#090d14" strokeWidth={2} />
                    <text
                      y={radius + 13}
                      textAnchor="middle"
                      fill="var(--color-text-primary)"
                      fontSize="10"
                      fontWeight={isSelected ? '700' : '500'}
                    >
                      {node.name.length > 18 ? `${node.name.slice(0, 16)}..` : node.name}
                    </text>
                  </g>
                );
              })}
            </g>
          </svg>
        </div>
      </section>

      <div className="grid-auto-lg">
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: '12px' }}>
            Select Source Component ({graphData.nodes.length} nodes)
          </h2>
          <div className="flex-col-sm" style={{ maxHeight: '420px', overflowY: 'auto' }}>
            {graphData.nodes.map((node) => {
              const isSelected = activeNode?.id === node.id;
              return (
                <button
                  key={node.id}
                  type="button"
                  onClick={() => setSelectedNodeId(node.id)}
                  aria-pressed={isSelected}
                  className={`graph-node-item ${isSelected ? 'is-selected' : ''}`}
                >
                  <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '220px' }}>
                    <div style={{ fontSize: 'var(--text-md)', fontWeight: 600 }}>
                      {node.name}
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                      {node.path}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <RiskBadge level={node.risk_level} label={String(node.risk_score)} />
                    <div style={{ fontSize: '10px', color: 'var(--color-text-muted)', marginTop: '2px' }}>
                      {node.direct_dependents_count} dependents
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {activeNode && (
          <div className="card flex-col-md">
            <div className="flex-between" style={{ alignItems: 'flex-start' }}>
              <div>
                <span style={{ fontSize: 'var(--text-xs)', textTransform: 'uppercase', color: 'var(--color-text-muted)', fontWeight: 600 }}>
                  Active Component Inspection
                </span>
                <h2 style={{ fontSize: '16px', fontWeight: 700, wordBreak: 'break-all' }}>
                  {activeNode.path}
                </h2>
              </div>
              <div className="flex-row">
                <RiskBadge level={activeNode.risk_level} label={`Intrinsic: ${activeNode.risk_score}/100`} />
                {blastSummary && (
                  <RiskBadge
                    level="INFO"
                    label={`Blast: ${blastSummary.propagation_impact_score}/100 (${blastSummary.scope_estimate})`}
                  />
                )}
              </div>
            </div>

            <div>
              <div style={{ fontSize: 'var(--text-md)', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
                Direct Dependents in Propagation Path ({directDependents.length})
              </div>
              {directDependents.length > 0 ? (
                <div className="flex-col-sm">
                  {directDependents.map((dep, idx) => (
                    <div key={idx} className="card card-subtle flex-between" style={{ padding: '8px 10px', fontSize: 'var(--text-sm)' }}>
                      <code>{dep.source}</code>
                      <span style={{ color: 'var(--color-accent-sky)', fontSize: 'var(--text-xs)', fontWeight: 600 }}>
                        {dep.type}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="card card-subtle" style={{ padding: '10px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                  No inbound dependents detected. Downstream blast radius is strictly <strong>0 (ISOLATED)</strong>.
                </div>
              )}
            </div>

            <div>
              <div style={{ fontSize: 'var(--text-md)', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
                Dependencies Consumed ({directDependencies.length})
              </div>
              {directDependencies.length > 0 ? (
                <div className="flex-col-sm">
                  {directDependencies.map((dep, idx) => (
                    <div key={idx} className="card card-subtle flex-between" style={{ padding: '8px 10px', fontSize: 'var(--text-sm)' }}>
                      <code>{dep.target}</code>
                      <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)' }}>
                        {dep.type}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                  Leaf component (zero internal sub-dependencies).
                </div>
              )}
            </div>

            <div style={{ borderTop: '1px solid var(--color-border)', paddingTop: '12px', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                onClick={() =>
                  onViewEvidence(
                    `Graph Coupling: ${activeNode.path}`,
                    'AST & Co-Change Coupling Evidence',
                    {
                      node: activeNode.path,
                      intrinsic_risk_score: activeNode.risk_score,
                      blast_scope: blastSummary?.scope_estimate ?? 'ISOLATED',
                      propagation_impact_score: blastSummary?.propagation_impact_score ?? 0,
                      direct_dependents_count: directDependents.length,
                      direct_dependencies_count: directDependencies.length,
                    }
                  )
                }
                className="btn btn-secondary btn-sm"
              >
                View Coupling Evidence
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PropagationGraphPage;
