import React, { useState } from 'react';
import { Network, ArrowRight, ShieldAlert, Eye } from 'lucide-react';
import { PropagationGraphResponse } from '../types';

interface PropagationGraphPageProps {
  graphData: PropagationGraphResponse | null;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const PropagationGraphPage: React.FC<PropagationGraphPageProps> = ({
  graphData,
  onViewEvidence
}) => {
  const [selectedNodeId, setSelectedNodeId] = useState<string>('');

  if (!graphData || graphData.nodes.length === 0) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No graph propagation data available for this repository.
      </div>
    );
  }

  const activeNode = graphData.nodes.find(n => n.id === selectedNodeId) || graphData.nodes[0];
  const blastSummary = graphData.blast_radius_summary.find(b => b.target_file === activeNode?.path) || graphData.blast_radius_summary[0];

  const directDependents = graphData.edges
    .filter(e => e.target === activeNode?.id)
    .map(e => ({ source: e.source, type: e.relationship_type, evidence: e.evidence }));

  const directDependencies = graphData.edges
    .filter(e => e.source === activeNode?.id)
    .map(e => ({ target: e.target, type: e.relationship_type, evidence: e.evidence }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 5: Structural &amp; Dynamic Couplings
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Risk Propagation Graph &amp; Potential Blast Radius
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Separates intrinsic component complexity from downstream propagation impact across source code dependencies and co-changes.
        </p>
      </div>

      {/* Distinction Banner (P0.5) */}
      <div className="card" style={{ background: '#0d131f', fontSize: '13px', color: 'var(--text-secondary)', borderLeft: '4px solid var(--accent-sky)' }}>
        <strong style={{ color: '#f8fafc' }}>Propagation Principle:</strong> A component may carry high intrinsic complexity, but if it has zero downstream dependents, its potential propagation impact is strictly <strong>0 (ISOLATED)</strong>.
      </div>

      {/* Main Interactive Inspection Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        {/* Node Selector Panel */}
        <div className="card">
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px' }}>
            Select Source Component ({graphData.nodes.length} nodes)
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '420px', overflowY: 'auto' }}>
            {graphData.nodes.map(node => (
              <div
                key={node.id}
                onClick={() => setSelectedNodeId(node.id)}
                style={{
                  padding: '10px 12px',
                  borderRadius: '4px',
                  border: '1px solid',
                  borderColor: activeNode?.id === node.id ? 'var(--accent-sky)' : 'var(--border-color)',
                  background: activeNode?.id === node.id ? '#1e293b' : '#0d131f',
                  cursor: 'pointer',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
                }}
              >
                <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '200px' }}>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>{node.name}</div>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{node.path}</div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <span className={`risk-badge ${node.risk_level}`}>
                    {node.risk_score}
                  </span>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                    {node.direct_dependents_count} dependents
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Selected Component Inspection & Blast Radius */}
        {activeNode && (
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px' }}>
              <div>
                <span style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600 }}>
                  Active Component Inspection
                </span>
                <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc' }}>
                  {activeNode.path}
                </h3>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <span className={`risk-badge ${activeNode.risk_level}`} title="Intrinsic Local Risk">
                  Intrinsic: {activeNode.risk_score}/100
                </span>
                {blastSummary && (
                  <span className="risk-badge" style={{ background: 'rgba(2, 132, 199, 0.2)', color: 'var(--accent-sky)', border: '1px solid rgba(2, 132, 199, 0.4)' }}>
                    Blast: {blastSummary.propagation_impact_score}/100 ({blastSummary.scope_estimate})
                  </span>
                )}
              </div>
            </div>

            {/* Inbound Dependents (Blast Radius) */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Direct Dependents in Propagation Path ({directDependents.length})
              </div>
              {directDependents.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {directDependents.map((dep, idx) => (
                    <div key={idx} style={{ padding: '8px 10px', background: '#0d131f', border: '1px solid var(--border-color)', borderRadius: '4px', fontSize: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <code>{dep.source}</code>
                      <span style={{ color: 'var(--accent-sky)', fontSize: '11px', fontWeight: 600 }}>
                        {dep.type}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '10px', background: '#0d131f', borderRadius: '4px' }}>
                  No inbound dependents detected. Downstream blast radius is strictly <strong>0 (ISOLATED)</strong>.
                </div>
              )}
            </div>

            {/* Direct Outbound Dependencies */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Dependencies Consumed ({directDependencies.length})
              </div>
              {directDependencies.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {directDependencies.map((dep, idx) => (
                    <div key={idx} style={{ padding: '8px 10px', background: '#0d131f', border: '1px solid var(--border-color)', borderRadius: '4px', fontSize: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <code>{dep.target}</code>
                      <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                        {dep.type}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  Leaf component (zero internal sub-dependencies).
                </div>
              )}
            </div>

            {/* Evidence button */}
            <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '12px', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                onClick={() => onViewEvidence(
                  `Graph Coupling: ${activeNode.path}`,
                  'AST & Co-Change Coupling Evidence',
                  { node: activeNode, blastSummary, directDependents, directDependencies }
                )}
                className="btn btn-secondary"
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
