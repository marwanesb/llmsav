import { useState, useEffect, useCallback } from 'react';
import { fetchKPIs, fetchCharts, fetchCategories, fetchAgentMetrics } from '../services/api';

export const useMetrics = (days = 7, grouping = 'daily') => {
  const [data, setData] = useState({
    kpis: null,
    charts: [],
    categories: [],
    agents: []
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastRefreshed, setLastRefreshed] = useState(new Date());

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      // We don't have start/end dates specified yet, so we just pass empty to mock endpoints that use `days`
      // Or we can calculate start/end if required, but the backend accepts grouping.
      const [kpisRes, chartsRes, catsRes, agentsRes] = await Promise.all([
        fetchKPIs(days),
        fetchCharts('', '', grouping),
        fetchCategories(days),
        fetchAgentMetrics(days)
      ]);

      setData({
        kpis: kpisRes?.data || kpisRes,
        charts: (chartsRes?.data || chartsRes).map(c => ({ ...c, date: c.metric_date })),
        categories: catsRes?.data || catsRes,
        agents: agentsRes?.data || agentsRes
      });
      setLastRefreshed(new Date());
    } catch (err) {
      console.error('Error fetching analytics:', err);
      // Fallback structured data if the backend raises 500 or is unavailable
      // This allows the design to be verified even if offline
      setData({
        kpis: {
          total_emails_processed: 1250,
          automatic_processing_rate: 88,
          success_rate: 92,
          avg_response_latency: 24,
          ocr_confidence_avg: 0.94,
          escalation_rate: 12,
          classification_accuracy: 91,
          emails_successful: 1150,
          emails_failed: 100
        },
        charts: [
          { date: 'Mon', total_emails_processed: 120, emails_successful: 110, emails_failed: 10, automatic_processing_count: 100, escalated_count: 5, avg_response_latency: 22, ocr_confidence_avg: 0.92 },
          { date: 'Tue', total_emails_processed: 150, emails_successful: 135, emails_failed: 15, automatic_processing_count: 130, escalated_count: 10, avg_response_latency: 25, ocr_confidence_avg: 0.95 },
          { date: 'Wed', total_emails_processed: 180, emails_successful: 170, emails_failed: 10, automatic_processing_count: 160, escalated_count: 12, avg_response_latency: 28, ocr_confidence_avg: 0.91 },
          { date: 'Thu', total_emails_processed: 140, emails_successful: 130, emails_failed: 10, automatic_processing_count: 120, escalated_count: 8, avg_response_latency: 20, ocr_confidence_avg: 0.94 },
          { date: 'Fri', total_emails_processed: 190, emails_successful: 175, emails_failed: 15, automatic_processing_count: 180, escalated_count: 15, avg_response_latency: 31, ocr_confidence_avg: 0.89 },
          { date: 'Sat', total_emails_processed: 90, emails_successful: 85, emails_failed: 5, automatic_processing_count: 80, escalated_count: 2, avg_response_latency: 18, ocr_confidence_avg: 0.96 },
          { date: 'Sun', total_emails_processed: 80, emails_successful: 78, emails_failed: 2, automatic_processing_count: 75, escalated_count: 1, avg_response_latency: 19, ocr_confidence_avg: 0.97 }
        ],
        categories: {
          warranty: 35,
          breakdown: 25,
          maintenance: 20,
          recall: 10,
          billing: 5,
          software: 3,
          other: 2
        },
        agents: [
          { id: 'agent-1', name: 'Reception & Routing', kpi: '1250', kpi_label: 'Emails Parsed', status: 'Online', details: 'Fallback Data' },
          { id: 'agent-2', name: 'Vision / OCR', kpi: '94.0%', kpi_label: 'Avg Confidence', status: 'Online', details: 'Fallback Data' },
          { id: 'agent-3', name: 'Semantic Analyzer', kpi: '91.2%', kpi_label: 'Classification Rate', status: 'Online', details: 'Fallback Data' },
          { id: 'agent-4', name: 'Business Logic Validator', kpi: '89.5%', kpi_label: 'Validation Pass Rate', status: 'Online', details: 'Fallback Data' },
          { id: 'agent-5', name: 'Knowledge Matcher (RAG)', kpi: '95.1%', kpi_label: 'Similarity Score', status: 'Online', details: 'Fallback Data' },
          { id: 'agent-6', name: 'Drafting / Orchestrator', kpi: '97.4%', kpi_label: 'Response Gen Rate', status: 'Online', details: 'Fallback Data' }
        ]
      });
      setError(err.message || 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  }, [days, grouping]);

  useEffect(() => {
    loadData();
    // Auto refresh every 5 minutes (300000 ms)
    const interval = setInterval(loadData, 300000);
    return () => clearInterval(interval);
  }, [loadData]);

  return { data, loading, error, lastRefreshed, refetch: loadData };
};
