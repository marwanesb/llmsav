import React from 'react';
import './ReportTable.css';

const ReportTable = ({ ArrayTickets }) => {
  if (!ArrayTickets || ArrayTickets.length === 0) {
    return <div className="no-data-msg">No tickets found for the selected filters.</div>;
  }

  const formatEntities = (entities) => {
    if (!entities) return '-';
    try {
      const data = typeof entities === 'string' ? JSON.parse(entities) : entities;
      return Object.entries(data)
        .filter(([_, v]) => v && v !== 'None' && v !== 'null')
        .map(([k, v]) => `${k}: ${v}`)
        .join(', ');
    } catch {
      return '-';
    }
  };

  const getResponseText = (aiResult) => {
    if (!aiResult) return '-';
    return aiResult.response_draft?.response_text || aiResult.response_draft || '-';
  };

  return (
    <div className="report-table-wrapper">
      <table className="report-styled-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Sender</th>
            <th>Vehicle / VIN</th>
            <th>Issue Summary</th>
            <th>Lang</th>
            <th>Status</th>
            <th>Entities Extracted</th>
            <th>AI Response Draft</th>
            <th>Date</th>
          </tr>
        </thead>
        <tbody>
          {ArrayTickets.map((ticket, idx) => (
            <tr key={ticket.id} className={idx % 2 === 0 ? 'row-even' : 'row-odd'}>
              <td className="cell-id">{ticket.id.slice(0, 8)}...</td>
              <td className="cell-sender">{ticket.customerName || '-'}</td>
              <td className="cell-vehicle">
                <div className="v-model">{ticket.model || 'Unknown'}</div>
                <div className="v-vin">{ticket.vin || '-'}</div>
              </td>
              <td className="cell-summary">{ticket.customer_message?.slice(0, 150)}...</td>
              <td className="cell-lang">{ticket.language || '-'}</td>
              <td className="cell-status">
                <span className={`status-pill status-${ticket.status}`}>
                  {ticket.status}
                </span>
              </td>
              <td className="cell-entities">{formatEntities(ticket.aiResult?.normalized_context?.key_entities || ticket.extracted_entities)}</td>
              <td className="cell-response">
                <div className="response-preview">
                  {getResponseText(ticket.aiResult)}
                </div>
              </td>
              <td className="cell-date">
                {new Date(ticket.submittedAt || ticket.created_at).toLocaleDateString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default ReportTable;
