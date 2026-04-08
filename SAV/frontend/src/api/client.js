import axios from 'axios';

const BASE_URL = '/api/v1';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 300000, // 5 minutes for general requests
});

// Dedicated axios instance for long-running LLM calls - bypasses Vite proxy timeout
const directApi = axios.create({
  baseURL: 'http://localhost:8000/api/v1',
  timeout: 600000, // 10 minutes
});

/**
 * Process a customer support ticket
 * @param {Object} data - ProcessRequest fields
 */
export async function processTicket(data) {
  const response = await directApi.post('/process', data);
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

/**
 * Get all tickets from the backend
 */
export async function getBackendTickets() {
  const response = await api.get('/tickets');
  return response.data;
}

/**
 * Delete a ticket from the backend
 * @param {string} id 
 */
export async function deleteBackendTicket(id) {
  const response = await api.delete(`/tickets/${id}`);
  return response.data;
}

/**
 * Update a ticket in the backend
 * @param {string} id 
 * @param {Object} updates 
 */
export async function updateBackendTicket(id, updates) {
  const response = await api.post(`/tickets/${id}`, updates);
  return response.data;
}

/**
 * Clear all tickets from the backend
 */
export async function clearBackendTickets() {
  const response = await api.post('/tickets/clear');
  return response.data;
}

/**
 * Get the current listening email setting
 */
export async function getEmailSettings() {
  const response = await api.get('/settings/email');
  return response.data;
}

/**
 * Update the listening email setting
 * @param {string} email 
 */
export async function updateEmailSettings(email) {
  const response = await api.post('/settings/email', { email });
  return response.data;
}

/**
 * Simulate an incoming email (for testing)
 * @param {Object} payload {sender, subject, body}
 */
export async function simulateEmail(payload) {
  const response = await api.post('/webhook/email', payload);
  return response.data;
}

/**
 * Send AI reply to the customer by email
 * @param {string} to_email - Recipient email address
 * @param {string} subject - Email subject
 * @param {string} body - Email body (AI-generated response)
 */
export async function sendReply({ to_email, subject, body }) {
  const response = await directApi.post('/send-reply', { to_email, subject, body });
  return response.data;
}
