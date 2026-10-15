import React, { useState } from 'react';
import { Network, ArrowRight, ShieldAlert, Eye, Search } from 'lucide-react';
import { PropagationGraphResponse, GraphNode } from '../types';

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
          Constructs dependency and historical co-change graphs to model how changes or defects potentially propagate across modules.
        </p>
      </div>

      {/* Graph Overview Summary Header */}
      <div className="card" style={{ display: 'flex', gap: '24px', flexWrap: 'wrap' }}>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>GRAPH NODES (COMPONENTS)</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>
            {graphData.nodes.length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>COUPLING EDGES</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>
            {graphData.edges.length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>HIGH-RISK HUBS</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--risk-high)' }}>
            {graphData.nodes.filter(n => n.risk_score >= 50).length}
          </div>
        </div>
      </div>

      {/* Main Interactive Inspection Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        {/* Node Selector Panel */}
        <div className="card">
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px' }}>
            Select Component to Inspect Blast Radius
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
                <span className={`risk-badge ${node.risk_level}`}>
                  {node.risk_score}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Selected Node Potential Blast Radius Panel */}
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
              <span className={`risk-badge ${activeNode.risk_level}`}>
                {activeNode.risk_level} RISK ({activeNode.risk_score}/100)
              </span>
            </div>

            {/* Inbound & Outbound Couplings */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Potentially Affected Direct Dependents ({directDependents.length})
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
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  No inbound dependents detected. Potential blast radius is strictly isolated.
                </div>
              )}
            </div>

            {/* Direct Dependencies */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Direct Component Dependencies ({directDependencies.length})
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
                  { node: activeNode, directDependents, directDependencies }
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
