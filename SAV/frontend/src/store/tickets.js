import { deleteBackendTicket, clearBackendTickets, getBackendTickets, updateBackendTicket } from '../api/client';

const STORAGE_KEY = 'sav_cached_tickets';
// Max number of tickets to keep in localStorage (lightweight metadata only)
const MAX_CACHE_SIZE = 50;

/**
 * Strip heavy data from a ticket before storing in localStorage.
 * The backend is the source of truth — we only cache lightweight metadata.
 */
function lightweightTicket(t) {
  return {
    id: t.id,
    customerName: t.customerName,
    subject: t.subject,
    customer_message: t.customer_message,
    status: t.status,
    submittedAt: t.submittedAt,
    vin: t.vin,
    model: t.model,
    mileage: t.mileage,
    customerEmail: t.customerEmail,
    language: t.language,
    category: t.category,
    // Intentionally NOT caching: attachments (base64 images), aiResult, replies
  };
}

export function getLocalTickets() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

function saveToCache(tickets) {
  try {
    // Keep only lightweight metadata and cap the size
    const lightweight = tickets.slice(0, MAX_CACHE_SIZE).map(lightweightTicket);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(lightweight));
  } catch (e) {
    // If localStorage is still full, clear it and try once more
    console.warn('[Cache] localStorage write failed, clearing and retrying...', e);
    try {
      localStorage.removeItem(STORAGE_KEY);
      const lightweight = tickets.slice(0, 20).map(lightweightTicket);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(lightweight));
    } catch (e2) {
      console.error('[Cache] Could not write to localStorage at all:', e2);
    }
  }
}

/**
 * Get all tickets (primary: backend, fallback: local cache)
 */
export async function getAllTickets(dateFilter = null) {
  // Cleanup old storage keys from previous versions
  ['stellantis_tickets', 'sav_cached_tickets_old'].forEach(key => {
    if (localStorage.getItem(key)) localStorage.removeItem(key);
  });

  const cached = getLocalTickets();
  try {
    const backend = await getBackendTickets();
    // Use backend tickets as primary, keep local-only ones (manually created)
    const localOnly = cached.filter(t => t.id.startsWith('local-'));
    let merged = [...backend, ...localOnly].sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));
    
    if (dateFilter) {
      merged = merged.filter(t => {
        try {
          const d = new Date(t.submittedAt);
          const y = d.getFullYear();
          const m = String(d.getMonth() + 1).padStart(2, '0');
          const day = String(d.getDate()).padStart(2, '0');
          return `${y}-${m}-${day}` === dateFilter;
        } catch { return false; }
      });
    }

    // Cache only lightweight version to avoid localStorage overflow
    saveToCache(merged);
    return merged;
  } catch (err) {
    console.error('Failed to fetch backend tickets:', err);
    // Fallback to cache if backend is unreachable
    return cached;
  }
}

export function addTicket(ticket) {
  const tickets = getLocalTickets();
  const newTicket = {
    ...lightweightTicket(ticket),
    id: `local-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    submittedAt: new Date().toISOString(),
    status: 'pending',
    aiResult: null,
  };
  tickets.unshift(newTicket);
  saveToCache(tickets);
  return newTicket;
}

/**
 * Unified update function
 */
export async function updateTicket(id, updates) {
  const tickets = getLocalTickets();
  const idx = tickets.findIndex(t => t.id === id);
  
  // Update locally first for immediate UI feedback (lightweight only)
  if (idx !== -1) {
    tickets[idx] = { ...tickets[idx], ...lightweightTicket({ ...tickets[idx], ...updates }) };
    saveToCache(tickets);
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
  // Update local cache immediately
  const tickets = getLocalTickets().filter(t => t.id !== id);
  saveToCache(tickets);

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
