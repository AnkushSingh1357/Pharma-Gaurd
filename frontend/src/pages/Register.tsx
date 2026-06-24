import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { getApiUrl } from '../utils/api';

export default function Register() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('Patient');
  const [medicalLicense, setMedicalLicense] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleRegister = async (e: any) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const response = await fetch(getApiUrl('/api/auth/register'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, role, medical_license_number: role === 'HCP' ? medicalLicense : null })
      });
      
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Registration failed');
      
      setSuccess(true);
      setTimeout(() => navigate('/'), 2000);
    } catch (err: any) {
      setError(err.message);
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card glass-panel">
        <h2>PharmaGuard</h2>
        {success ? (
          <div style={{ textAlign: 'center', color: 'var(--success)' }}>
            <p>Registration successful! Redirecting to login...</p>
          </div>
        ) : (
          <form onSubmit={handleRegister}>
            <div className="form-group">
              <label>Email Address</label>
              <input type="email" value={email} onChange={e => setEmail(e.target.value)} className="glass-input" required />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input type="password" value={password} onChange={e => setPassword(e.target.value)} className="glass-input" required minLength={6} />
            </div>
            <div className="form-group">
              <label>Role</label>
              <select value={role} onChange={e => setRole(e.target.value)} className="glass-input">
                <option value="Patient">Patient</option>
                <option value="HCP">Healthcare Professional (HCP)</option>
              </select>
            </div>
            {role === 'HCP' && (
              <div className="form-group">
                <label>Medical License Number (Required for HCP)</label>
                <input type="text" value={medicalLicense} onChange={e => setMedicalLicense(e.target.value)} className="glass-input" required placeholder="e.g. NPI-12345678" />
              </div>
            )}
            {error && <p className="error-msg">{error}</p>}
            <button type="submit" className="btn-primary" style={{ width: '100%', marginTop: '1.5rem' }} disabled={loading}>
              {loading ? 'Creating Account...' : 'Register'}
            </button>
          </form>
        )}
        <p style={{ textAlign: 'center', marginTop: '1.5rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
          Already have an account? <Link to="/" style={{ color: 'var(--accent-blue)', textDecoration: 'none' }}>Sign In</Link>
        </p>
      </div>
    </div>
  );
}
