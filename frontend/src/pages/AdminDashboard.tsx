import { useState, useEffect } from 'react';
import { LogOut, CheckCircle } from 'lucide-react';
import { getApiUrl } from '../utils/api';

export default function AdminDashboard({ token, setToken }: any) {
  const [pending, setPending] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchPending = async () => {
    try {
      const response = await fetch(getApiUrl('/api/admin/pending'), {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to fetch pending HCPs');
      const data = await response.json();
      setPending(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPending();
  }, []);

  const handleApprove = async (id: number) => {
    try {
      const response = await fetch(getApiUrl(`/api/admin/approve/${id}`), {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to approve HCP');
      // Remove from list
      setPending(pending.filter(p => p.id !== id));
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="app-container" style={{ flexDirection: 'column' }}>
      <nav className="dashboard-nav glass-panel" style={{ margin: '1rem', borderRadius: '12px' }}>
        <div>
          <h2 style={{ fontSize: '1.2rem', fontWeight: '600' }}>PharmaGuard Admin</h2>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>HCP Approval Queue</span>
        </div>
        <div className="nav-links">
          <button onClick={() => setToken(null)} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <LogOut size={16} /> Sign Out
          </button>
        </div>
      </nav>

      <main style={{ padding: '2rem' }}>
        <h3>Pending HCP Registrations</h3>
        {error && <p className="error-msg">{error}</p>}
        
        {loading ? (
          <p style={{ marginTop: '1rem', color: 'var(--text-muted)' }}>Loading queue...</p>
        ) : pending.length === 0 ? (
          <p style={{ marginTop: '1rem', color: 'var(--text-muted)' }}>No pending registrations.</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
            {pending.map(user => (
              <div key={user.id} className="glass-panel" style={{ padding: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h4 style={{ color: 'var(--text-main)', marginBottom: '0.5rem' }}>{user.email}</h4>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>License Number: <span style={{ color: 'var(--accent-blue)' }}>{user.license}</span></p>
                </div>
                <button 
                  onClick={() => handleApprove(user.id)}
                  style={{ 
                    background: 'rgba(16, 185, 129, 0.2)', 
                    color: 'var(--success)', 
                    border: '1px solid rgba(16, 185, 129, 0.4)',
                    padding: '0.5rem 1rem',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    fontWeight: 'bold',
                    transition: 'all 0.2s'
                  }}
                  onMouseOver={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.3)'}
                  onMouseOut={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.2)'}
                >
                  <CheckCircle size={18} /> Approve HCP
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
