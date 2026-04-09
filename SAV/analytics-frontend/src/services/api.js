import axios from 'axios';

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1/analytics',
  timeout: 10000,
});

export const fetchKPIs = async (days = 7) => {
  const response = await api.get(`/kpis?days=${days}`);
  return response.data;
};

export const fetchCharts = async (startDate = '', endDate = '', grouping = 'daily') => {
  let url = `/charts?grouping=${grouping}`;
  if (startDate) url += `&start_date=${startDate}`;
  if (endDate) url += `&end_date=${endDate}`;
  
  const response = await api.get(url);
  return response.data;
};

export const fetchCategories = async (days = 7) => {
  const response = await api.get(`/categories?days=${days}`);
  return response.data;
};

export const fetchAgentMetrics = async (days = 7) => {
  const response = await api.get(`/agents?days=${days}`);
  return response.data;
};
