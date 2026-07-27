import React from 'react';

export default function Home({ onSelectWorkflow }) {
  return (
    <div style={{ padding: '2rem', fontFamily: 'sans-serif', maxWidth: '1000px', margin: '0 auto' }}>
      <header style={{ textAlign: 'center', marginBottom: '3rem' }}>
        <h1 style={{ fontSize: '2.5rem', color: '#1E293B', marginBottom: '0.5rem' }}>NyayaSetu</h1>
        <p style={{ fontSize: '1.2rem', color: '#64748B' }}>
          Human-in-the-Loop, Multi-Agent AI Access-to-Justice Platform
        </p>
      </header>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
        {/* Entry Path 1: Citizen Legal Assistance */}
        <div style={{
          border: '2px solid #3B82F6',
          borderRadius: '12px',
          padding: '2rem',
          backgroundColor: '#EFF6FF',
          cursor: 'pointer'
        }}>
          <h2 style={{ color: '#1E40AF', marginTop: 0 }}>1. Citizen Legal Assistance</h2>
          <p style={{ color: '#334155' }}>
            Help with everyday legal problems such as rental deposit disputes, consumer grievances, salary/PF issues, RTI filings, and contract review.
          </p>
          <button style={{
            backgroundColor: '#2563EB',
            color: 'white',
            border: 'none',
            padding: '0.75rem 1.5rem',
            borderRadius: '6px',
            cursor: 'pointer',
            fontWeight: 'bold'
          }}>
            Get Citizen Support &rarr;
          </button>
        </div>

        {/* Entry Path 2: Undertrial / Court Case Support */}
        <div style={{
          border: '2px solid #059669',
          borderRadius: '12px',
          padding: '2rem',
          backgroundColor: '#ECFDF5',
          cursor: 'pointer'
        }}>
          <h2 style={{ color: '#065F46', marginTop: 0 }}>2. Undertrial / Court Case Support</h2>
          <p style={{ color: '#334155' }}>
            Help authorised users, legal-aid workers, and families with CNR/FIR intake, court orders, bail review screening, and legal-aid routing.
          </p>
          <button style={{
            backgroundColor: '#059669',
            color: 'white',
            border: 'none',
            padding: '0.75rem 1.5rem',
            borderRadius: '6px',
            cursor: 'pointer',
            fontWeight: 'bold'
          }}>
            Get Undertrial Support &rarr;
          </button>
        </div>
      </div>

      <footer style={{ marginTop: '4rem', padding: '1rem', borderTop: '1px solid #E2E8F0', fontSize: '0.875rem', color: '#94A3B8', textAlign: 'center' }}>
        NyayaSetu provides legal information, workflow assistance, and legal-aid coordination. It does not replace qualified lawyers or courts.
      </footer>
    </div>
  );
}
