import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import AdminDashboard from './pages/AdminDashboard';

export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [role, setRole] = useState<string | null>(localStorage.getItem('role'));
  const [isVerified, setIsVerified] = useState<boolean>(localStorage.getItem('isVerified') === 'true');

  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token);
      localStorage.setItem('role', role || '');
      localStorage.setItem('isVerified', String(isVerified));
    } else {
      localStorage.removeItem('token');
      localStorage.removeItem('role');
      localStorage.removeItem('isVerified');
    }
  }, [token, role, isVerified]);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={!token ? <Login setToken={setToken} setRole={setRole} setIsVerified={setIsVerified} /> : <Navigate to={role === 'Admin' ? "/admin" : "/dashboard"} />} />
        <Route path="/register" element={<Register />} />
        <Route path="/dashboard" element={token ? <Dashboard token={token} role={role} isVerified={isVerified} setToken={setToken} /> : <Navigate to="/" />} />
        <Route path="/admin" element={token && role === 'Admin' ? <AdminDashboard token={token} setToken={setToken} /> : <Navigate to="/" />} />
      </Routes>
    </BrowserRouter>
  );
}
