import React from 'react';
import { 
  CheckCircle, 
  AlertTriangle, 
  Clock, 
  Target, 
  Bot, 
  UserX 
} from 'lucide-react';

export const KPIGrid = ({ kpis }) => {
  if (!kpis) return null;

  const thresholds = {
    automation: 85, // >= 85 is green
    success: 90, // >= 90 is green
    latency: 30, // < 30 is green
    ocr: 0.9,    // > 0.9 is green
    escalation: 15 // < 15 is green
  };

  const getStatus = (value, threshold, isReversed = false) => {
    if (isReversed) {
      return value < threshold ? 'status-success' : 'status-warning';
    }
    return value >= threshold ? 'status-success' : 'status-warning';
  };

  const kpiData = [
    {
      title: 'Total Emails',
      value: kpis.total_emails_processed,
      icon: <CheckCircle size={20} />,
      status: 'status-success',
      trend: { value: '+12%', type: 'positive' }
    },
    {
      title: 'Automation Rate',
      value: `${kpis.automatic_processing_rate}%`,
      icon: <Bot size={20} />,
      status: getStatus(kpis.automatic_processing_rate, thresholds.automation),
      trend: { value: 'target: 85%', type: kpis.automatic_processing_rate >= thresholds.automation ? 'positive' : 'negative' }
    },
    {
      title: 'Success Rate',
      value: `${kpis.success_rate}%`,
      icon: <Target size={20} />,
      status: getStatus(kpis.success_rate, thresholds.success),
      trend: { value: 'target: 90%', type: kpis.success_rate >= thresholds.success ? 'positive' : 'negative' }
    },
    {
      title: 'Avg Latency',
      value: `${kpis.avg_response_latency}ms`,
      icon: <Clock size={20} />,
      status: getStatus(kpis.avg_response_latency, thresholds.latency, true),
      trend: { value: 'target: <30s', type: kpis.avg_response_latency < thresholds.latency ? 'positive' : 'negative' }
    },
    {
      title: 'OCR Quality',
      value: (kpis.ocr_confidence_avg * 100).toFixed(1) + '%',
      icon: <Target size={20} />,
      status: getStatus(kpis.ocr_confidence_avg, thresholds.ocr),
      trend: { value: 'target: 90%', type: kpis.ocr_confidence_avg > thresholds.ocr ? 'positive' : 'negative' }
    },
    {
      title: 'Escalation Rate',
      value: `${kpis.escalation_rate}%`,
      icon: <UserX size={20} />,
      status: getStatus(kpis.escalation_rate, thresholds.escalation, true),
      trend: { value: 'target: <15%', type: kpis.escalation_rate < thresholds.escalation ? 'positive' : 'negative' }
    }
  ];

  return (
    <div className="kpi-grid">
      {kpiData.map((kpi, index) => (
        <div key={index} className={`glass-panel kpi-card ${kpi.status}`}>
          <div className="kpi-header">
            <span>{kpi.title}</span>
            <div className="kpi-icon" style={{ color: `var(--${kpi.status})` }}>{kpi.icon}</div>
          </div>
          <div className="kpi-value">{kpi.value}</div>
          <div className="kpi-footer mt-2">
            <span className={`kpi-trend ${kpi.trend.type}`}>{kpi.trend.value}</span>
          </div>
        </div>
      ))}
    </div>
  );
};
