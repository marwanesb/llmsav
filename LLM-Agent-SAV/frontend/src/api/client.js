import axios from 'axios';

const BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 300000, // Increased to 5 minutes for local Ollama processing
});

/**
 * Process a customer support ticket
 * @param {Object} data - ProcessRequest fields
 */
export async function processTicket(data) {
  const response = await api.post('/process', data);
  return response.data;
}

/**
 * Ingest a file into the knowledge base
 * @param {File} file - File object
 */
export async function ingestFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/ingest', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

/**
 * Health check
 */
export async function checkHealth() {
  const response = await api.get('/health');
  return response.data;
}
