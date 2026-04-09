import React from 'react';
import { Activity, Brain, Server, Shield, FileSearch, Send, Bot } from 'lucide-react';

const iconMap = {
  'agent-1': <Server size={24} />,
  'agent-2': <FileSearch size={24} />,
  'agent-3': <Brain size={24} />,
  'agent-4': <Shield size={24} />,
  'agent-5': <Activity size={24} />,
  'agent-6': <Send size={24} />
};

export function AgentPerformance({ agents }) {
  if (!agents || agents.length === 0) return null;

  return (
    <div className="agent-performance-container" style={{ marginBottom: '2rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
        <Bot size={24} className="text-accent-primary" />
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Autonomous Fleet Status</h2>
      </div>
      
      <div className="agent-grid" style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', 
        gap: '1.5rem' 
      }}>
        {agents.map((agent) => (
          <div key={agent.id} className="glass-panel agent-card" style={{ padding: '1.5rem', position: 'relative', overflow: 'hidden' }}>
            <div style={{ position: 'absolute', top: 0, right: 0, padding: '1rem', opacity: 0.1 }}>
              {iconMap[agent.id] || <Bot size={64} />}
            </div>
            
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
                  <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--status-success)', boxShadow: '0 0 8px var(--status-success)' }}></div>
                  <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)' }}>{agent.name}</h3>
                </div>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  {agent.id}
                </span>
              </div>
              <div style={{ color: 'var(--accent-primary)' }}>
                {iconMap[agent.id]}
              </div>
            </div>

            <div style={{ marginBottom: '1rem' }}>
              <div style={{ fontSize: '2.5rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1 }}>
                {agent.kpi}
              </div>
              <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>
                {agent.kpi_label}
              </div>
            </div>

            <div style={{ 
              marginTop: 'auto', 
              paddingTop: '1rem', 
              borderTop: '1px solid var(--border-light)',
              fontSize: '0.875rem',
              color: 'var(--text-muted)',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem'
            }}>
              <Activity size={14} />
              {agent.details}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
