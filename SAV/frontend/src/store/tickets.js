import { deleteBackendTicket, clearBackendTickets, getBackendTickets, updateBackendTicket } from '../api/client';

const STORAGE_KEY = 'sav_cached_tickets';

export function getLocalTickets() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

/**
 * Get all tickets (merged from backend and local cache)
 */
export async function getAllTickets(dateFilter = null) {
  // 1. Migration from old storage key if it exists
  const oldKey = 'stellantis_tickets';
  const oldDataStr = localStorage.getItem(oldKey);
  if (oldDataStr) {
    try {
      const oldData = JSON.parse(oldDataStr);
      const currentCache = getLocalTickets();
      const mergedCache = [...currentCache];
      oldData.forEach(oldItem => {
         if (!mergedCache.some(c => c.id === oldItem.id)) {
           mergedCache.push(oldItem);
         }
      });
      localStorage.setItem(STORAGE_KEY, JSON.stringify(mergedCache));
      localStorage.removeItem(oldKey);
    } catch (e) { console.error("Migration failed:", e); }
  }

  const cached = getLocalTickets();
  try {
    const backend = await getBackendTickets();
    // Use backend tickets as primary, keep local-only ones
    const localOnly = cached.filter(t => t.id.startsWith('local-'));
    let merged = [...backend, ...localOnly].sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));
    
    if (dateFilter) {
      merged = merged.filter(t => {
        try {
          const d = new Date(t.submittedAt);
          const y = d.getFullYear();
          const m = String(d.getMonth() + 1).padStart(2, '0');
          const day = String(d.getDate()).padStart(2, '0');
          const ticketDate = `${y}-${m}-${day}`;
          return ticketDate === dateFilter;
        } catch (e) { return false; }
      });
    }

    // Always update the cache with merged results
    localStorage.setItem(STORAGE_KEY, JSON.stringify(merged));
    return merged;
  } catch (err) {
    console.error("Failed to fetch backend tickets:", err);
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
  const tickets = getLocalTickets();
  const idx = tickets.findIndex(t => t.id === id);
  
  // Update locally first for immediate UI feedback
  if (idx !== -1) {
    tickets[idx] = { ...tickets[idx], ...updates };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
  }

  if (id.startsWith('local-')) {
    return idx !== -1 ? tickets[idx] : null;
  } else {
    try {
      return await updateBackendTicket(id, updates);
    } catch (err) {
      console.error("Backend update failed:", err);
      return idx !== -1 ? tickets[idx] : null;
    }
  }
}

export async function deleteTicket(id) {
  // Update local cache immediately
  const tickets = getLocalTickets().filter(t => t.id !== id);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));

  if (!id.startsWith('local-')) {
    try {
      await deleteBackendTicket(id);
    } catch (err) {
      console.error("Backend delete failed:", err);
      // Optional: re-insert into local storage or let next refresh handle it
    }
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

