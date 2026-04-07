import { deleteBackendTicket, clearBackendTickets, getBackendTickets, updateBackendTicket } from '../api/client';

const STORAGE_KEY = 'sav_cached_tickets';

// ─── Helpers ────────────────────────────────────────────────────────────────

export function getLocalTickets() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

/**
 * Safe localStorage setter — skips storage if data is too large
 */
function safeSetLocal(key, data) {
  try {
    const serialized = JSON.stringify(data);
    // Warn if approaching 4MB limit
    if (serialized.length > 4 * 1024 * 1024) {
      console.warn('Storage limit approaching, skipping cache update');
      return;
    }
    localStorage.setItem(key, serialized);
  } catch (e) {
    console.warn('localStorage quota exceeded, clearing cache:', e);
    localStorage.removeItem(key);
  }
}

// ─── Core Functions ──────────────────────────────────────────────────────────

/**
 * Get all tickets (backend is source of truth, local cache only for local-only tickets)
 */
export async function getAllTickets(dateFilter = null) {
  // Migration from old storage key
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
      safeSetLocal(STORAGE_KEY, mergedCache);
      localStorage.removeItem(oldKey);
    } catch (e) {
      console.error('Migration failed:', e);
    }
  }

  // Only keep local-only tickets in cache
  const localOnly = getLocalTickets().filter(t => t.id.startsWith('local-'));

  try {
    const backend = await getBackendTickets();

    // Backend is source of truth — never cache backend tickets locally
    let merged = [...backend, ...localOnly].sort(
      (a, b) => new Date(b.submittedAt) - new Date(a.submittedAt)
    );

    if (dateFilter) {
      merged = merged.filter(t => {
        try {
          const d = new Date(t.submittedAt);
          const ticketDate = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
          return ticketDate === dateFilter;
        } catch {
          return false;
        }
      });
    }

    // Only cache local-only tickets — not backend tickets
    safeSetLocal(STORAGE_KEY, localOnly);

    return merged;
  } catch (err) {
    console.error('Failed to fetch backend tickets:', err);
    // Fallback to local cache if backend is down
    return localOnly;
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
  safeSetLocal(STORAGE_KEY, tickets);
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
    safeSetLocal(STORAGE_KEY, tickets);
  }

  if (id.startsWith('local-')) {
    return idx !== -1 ? tickets[idx] : null;
  } else {
    try {
      return await updateBackendTicket(id, updates);
    } catch (err) {
      console.error('Backend update failed:', err);
      return idx !== -1 ? tickets[idx] : null;
    }
  }
}

export async function deleteTicket(id) {
  const tickets = getLocalTickets().filter(t => t.id !== id);
  safeSetLocal(STORAGE_KEY, tickets);

  if (!id.startsWith('local-')) {
    try {
      await deleteBackendTicket(id);
    } catch (err) {
      console.error('Backend delete failed:', err);
    }
  }
}

export async function clearAllTickets() {
  localStorage.removeItem(STORAGE_KEY);
  try {
    await clearBackendTickets();
  } catch (err) {
    console.error('Failed to clear backend tickets:', err);
  }
}