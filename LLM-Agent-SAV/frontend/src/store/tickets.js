import { deleteBackendTicket, clearBackendTickets, getBackendTickets, updateBackendTicket } from '../api/client';

const STORAGE_KEY = 'stellantis_tickets';

export function getLocalTickets() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

const CACHE_KEY = 'sav_cached_tickets';

/**
 * Get all tickets (merged from backend and local cache)
 */
export async function getAllTickets(dateFilter = null) {
  const cached = JSON.parse(localStorage.getItem(CACHE_KEY) || '[]');
  try {
    const backend = await getBackendTickets();
    // Use backend tickets as the primary source, keeping local-only ones if any
    const localOnly = cached.filter(t => t.id.startsWith('local-'));
    let merged = [...backend, ...localOnly].sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));
    
    if (dateFilter) {
      merged = merged.filter(t => {
        try {
          // Compare as LOCAL dates to match the user's view exactly
          const d = new Date(t.submittedAt);
          const y = d.getFullYear();
          const m = String(d.getMonth() + 1).padStart(2, '0');
          const day = String(d.getDate()).padStart(2, '0');
          const ticketDate = `${y}-${m}-${day}`;
          return ticketDate === dateFilter;
        } catch (e) { return false; }
      });
    }

    // Update the cache with the latest synced data
    if (merged.length > 0) {
      localStorage.setItem(CACHE_KEY, JSON.stringify(merged));
    }
    return merged;
  } catch (err) {
    console.error("Failed to fetch backend tickets:", err);
    // Return the full cached list on failure (backend down)
    return cached;
  }
}

export function addTicket(ticket) {
  const tickets = getLocalTickets();
  const newTicket = {
    ...ticket,
    id: `local-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    submittedAt: new Date().toISOString(),
    status: 'pending',
    aiResult: null,
  };
  tickets.unshift(newTicket);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
  return newTicket;
}

/**
 * Unified update function
 */
export async function updateTicket(id, updates) {
  if (id.startsWith('local-')) {
    const tickets = getLocalTickets();
    const idx = tickets.findIndex(t => t.id === id);
    if (idx !== -1) {
      tickets[idx] = { ...tickets[idx], ...updates };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
      return tickets[idx];
    }
    return null;
  } else {
    return await updateBackendTicket(id, updates);
  }
}

export async function deleteTicket(id) {
  if (id.startsWith('local-')) {
    const tickets = getLocalTickets().filter(t => t.id !== id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
  } else {
    await deleteBackendTicket(id);
  }
}

export async function clearAllTickets() {
  localStorage.removeItem(STORAGE_KEY);
  try {
    await clearBackendTickets();
  } catch (err) {
    console.error("Failed to clear backend tickets:", err);
  }
}

