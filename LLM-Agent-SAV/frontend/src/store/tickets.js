/**
 * Simple localStorage-based ticket store for demo purposes.
 * In production, this would be a backend database.
 */

const STORAGE_KEY = 'stellantis_tickets';

export function getTickets() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

export function addTicket(ticket) {
  const tickets = getTickets();
  const newTicket = {
    ...ticket,
    id: `ticket-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    submittedAt: new Date().toISOString(),
    status: 'pending', // 'pending' | 'processed'
    aiResult: null,
  };
  tickets.unshift(newTicket); // newest first
  localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
  return newTicket;
}

export function updateTicket(id, updates) {
  const tickets = getTickets();
  const idx = tickets.findIndex(t => t.id === id);
  if (idx !== -1) {
    tickets[idx] = { ...tickets[idx], ...updates };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
    return tickets[idx];
  }
  return null;
}

export function clearTickets() {
  localStorage.removeItem(STORAGE_KEY);
}

export function deleteTicket(id) {
  const tickets = getTickets().filter(t => t.id !== id);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
}
