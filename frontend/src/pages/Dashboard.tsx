import { useState, useRef, useEffect } from 'react';
import { Send, LogOut, ShieldAlert, FileText, Sun, Moon, Settings, User, Download, MessageSquare, PanelLeftClose, PanelLeftOpen, Trash2, Plus } from 'lucide-react';
import { getApiUrl } from '../utils/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

type Session = {
  id: string;
  title: string;
  history: any[];
};

export default function Dashboard({ token, role, isVerified, setToken }: any) {
  const [query, setQuery] = useState('');
  const [maxSources, setMaxSources] = useState(5);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [lightMode, setLightMode] = useState(localStorage.getItem('theme') === 'light');
  const [showSettings, setShowSettings] = useState(false);
  const [showProfile, setShowProfile] = useState(false);
  const [profileData, setProfileData] = useState<any>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load sessions on mount
  useEffect(() => {
    const fetchSessions = async () => {
      try {
        const res = await fetch(getApiUrl('/api/chat/sessions'), {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          setSessions(data);
          if (data.length > 0 && !currentSessionId) {
            setCurrentSessionId(data[0].id);
          }
        }
      } catch(err) {
        console.error(err);
      }
    };
    fetchSessions();
  }, [token]);

  const activeSession = sessions.find(s => s.id === currentSessionId);
  const history = activeSession ? activeSession.history : [];

  const handleNewChat = () => {
    setCurrentSessionId(null);
    setQuery('');
  };

  const handleDeleteSession = async (id: string, e: any) => {
    e.stopPropagation();
    if(confirm('Are you sure you want to delete this chat session?')) {
      try {
        await fetch(getApiUrl(`/api/chat/sessions/${id}`), {
          method: 'DELETE',
          headers: { 'Authorization': `Bearer ${token}` }
        });
        setSessions(prev => prev.filter(s => s.id !== id));
        if (currentSessionId === id) {
          setCurrentSessionId(null);
        }
      } catch(err) {
        console.error(err);
      }
    }
  };

  const handleExportSession = () => {
    if (!activeSession || activeSession.history.length === 0) return;
    
    let content = `PharmaGuard Intelligence Export\n===============================\n\n`;
    content += `Date: ${new Date().toLocaleString()}\n`;
    content += `Session: ${activeSession.title}\n\n`;
    
    activeSession.history.forEach((msg: any) => {
      if (msg.type === 'user') {
        content += `--- User ---\n${msg.text}\n\n`;
      } else if (msg.type === 'ai' && msg.response) {
        content += `--- AI ---\n`;
        if (msg.response.answer_statements && msg.response.answer_statements.length > 0) {
           content += `${msg.response.answer_statements.join('\n\n')}\n\n`;
        } else {
           content += `[Request Blocked: ${msg.response.policy_outcome}]\n\n`;
        }
        
        if (msg.response.ranked_claims && msg.response.ranked_claims.length > 0) {
           content += `Sources:\n`;
           msg.response.ranked_claims.forEach((claim: any) => {
             content += `- [${claim.source_id}] ${claim.text || claim.content || claim.claim}\n`;
           });
           content += `\n`;
        }
      } else if (msg.type === 'error') {
        content += `--- AI System Error ---\n${msg.text}\n\n`;
      }
    });

    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `PharmaGuard_Session_${activeSession.id}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleViewProfile = async () => {
    try {
      const response = await fetch(getApiUrl('/api/auth/me'), {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      setProfileData(data);
      setShowProfile(true);
      setShowSettings(false);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (!(event.target as Element).closest('.settings-dropdown')) {
        setShowSettings(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (lightMode) {
      document.body.classList.add('light-mode');
      localStorage.setItem('theme', 'light');
    } else {
      document.body.classList.remove('light-mode');
      localStorage.setItem('theme', 'dark');
    }
  }, [lightMode]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [history, loading, currentSessionId]);

  const handleLogout = () => {
    setToken(null);
  };

  const submitQuery = async (textToSubmit: string) => {
    if (!textToSubmit.trim()) return;

    const newMessage = { type: 'user', text: textToSubmit, id: Date.now() };
    let sessionId = currentSessionId;

    if (!sessionId) {
      // Create new session
      sessionId = Date.now().toString();
      const newSession = {
        id: sessionId,
        title: textToSubmit.length > 30 ? textToSubmit.substring(0, 30) + '...' : textToSubmit,
        history: [newMessage]
      };
      setSessions(prev => [newSession, ...prev]);
      setCurrentSessionId(sessionId);
    } else {
      // Update existing session
      setSessions(prev => prev.map(s => 
        s.id === sessionId ? { ...s, history: [...s.history, newMessage] } : s
      ));
    }

    setQuery('');
    setLoading(true);

    try {
      const response = await fetch(getApiUrl('/api/chat/ask'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ question: textToSubmit, max_sources: maxSources, session_id: sessionId })
      });

      const data = await response.json();
      
      setSessions(prev => prev.map(s => {
        if (s.id === sessionId) {
          return { ...s, history: [...s.history, { type: 'ai', response: data, id: Date.now() }] };
        }
        return s;
      }));
    } catch (err) {
      setSessions(prev => prev.map(s => {
        if (s.id === sessionId) {
          return { ...s, history: [...s.history, { type: 'error', text: 'Failed to communicate with Governance Gateway.' }] };
        }
        return s;
      }));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: any) => {
    e.preventDefault();
    submitQuery(query);
  };

  return (
    <div className="app-container" style={{ flexDirection: 'row' }}>
      
      {/* Sidebar */}
      <div className={`sidebar ${sidebarOpen ? '' : 'collapsed'}`}>
        <div className="sidebar-header" style={{ flexDirection: 'column', gap: '1rem', alignItems: 'stretch' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ fontSize: '1.1rem', margin: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <MessageSquare size={18} /> Chat Sessions
            </h3>
          </div>
          <button onClick={handleNewChat} className="btn-primary" style={{ padding: '8px', fontSize: '0.9rem', display: 'flex', gap: '0.4rem' }}>
            <Plus size={16} /> New Chat
          </button>
        </div>
        <div className="history-list">
          {sessions.length === 0 && (
            <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem', textAlign: 'center', marginTop: '2rem' }}>
              No chats yet. Start a new one!
            </div>
          )}
          {sessions.map((s) => (
            <div 
              key={s.id} 
              className={`history-item ${s.id === currentSessionId ? 'active' : ''}`} 
              onClick={() => setCurrentSessionId(s.id)}
              title={s.title}
              style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
            >
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.title}</span>
              <button onClick={(e) => handleDeleteSession(s.id, e)} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: '0 4px' }}>
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      </div>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <nav className="dashboard-nav glass-panel" style={{ margin: '1rem', borderRadius: '12px', position: 'relative', zIndex: 50, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <button onClick={() => setSidebarOpen(!sidebarOpen)} style={{ background: 'transparent', border: 'none', color: 'var(--text-main)', cursor: 'pointer', display: 'flex', alignItems: 'center' }}>
              {sidebarOpen ? <PanelLeftClose size={24} /> : <PanelLeftOpen size={24} />}
            </button>
            <div>
              <h2 style={{ fontSize: '1.2rem', fontWeight: '600' }}>PharmaGuard</h2>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.2rem' }}>
                Profile: <span style={{ color: 'var(--text-main)' }}>{role}</span>
                {role === 'HCP' && (
                  <span style={{
                    background: isVerified ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.2)',
                    color: isVerified ? 'var(--success)' : 'var(--danger)',
                    padding: '2px 8px',
                    borderRadius: '12px',
                    fontSize: '0.75rem'
                  }}>
                    {isVerified ? 'Verified License' : 'Pending Verification'}
                  </span>
                )}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            {currentSessionId && history.length > 0 && (
              <button onClick={handleExportSession} className="btn-export" title="Export Entire Chat" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '8px 12px', background: 'var(--bg-card)', border: '1px solid var(--glass-border)', color: 'var(--text-main)', borderRadius: '8px', cursor: 'pointer', fontSize: '0.9rem' }}>
                <Download size={16} /> Export Chat
              </button>
            )}
            <div className="nav-links settings-dropdown" style={{ position: 'relative' }}>
              <button onClick={() => setShowSettings(!showSettings)} style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', width: '40px', height: '40px', borderRadius: '50%', padding: '0' }}>
                <Settings size={20} />
              </button>
              
              {showSettings && (
              <div style={{
                position: 'absolute',
                top: '110%',
                right: 0,
                background: 'var(--bg-panel)',
                border: '1px solid var(--glass-border)',
                borderRadius: '12px',
                padding: '0.5rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.5rem',
                minWidth: '160px',
                boxShadow: 'var(--glass-shadow)',
                zIndex: 100
              }}>
                <button 
                  onClick={() => { setLightMode(!lightMode); setShowSettings(false); }} 
                  style={{ width: '100%', display: 'flex', alignItems: 'center', gap: '0.5rem', justifyContent: 'flex-start', margin: 0, border: 'none', background: 'transparent' }}
                >
                  {lightMode ? <Moon size={16} /> : <Sun size={16} />} {lightMode ? 'Dark Mode' : 'Light Mode'}
                </button>
                <button 
                  onClick={handleViewProfile} 
                  style={{ width: '100%', display: 'flex', alignItems: 'center', gap: '0.5rem', justifyContent: 'flex-start', margin: 0, border: 'none', background: 'transparent', color: 'var(--text-main)' }}
                >
                  <User size={16} /> View Profile
                </button>
                <div style={{ height: '1px', background: 'var(--glass-border)', margin: '0.2rem 0' }}></div>
                <button 
                  onClick={handleLogout} 
                  style={{ width: '100%', display: 'flex', alignItems: 'center', gap: '0.5rem', justifyContent: 'flex-start', margin: 0, border: 'none', background: 'transparent', color: 'var(--danger)' }}
                >
                  <LogOut size={16} /> Sign Out
                </button>
              </div>
            )}
          </div>
          </div>
        </nav>

        {/* Profile Modal */}
        {showProfile && profileData && (
          <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', zIndex: 9999, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div className="glass-panel" style={{ padding: '2rem', minWidth: '350px', display: 'flex', flexDirection: 'column', gap: '1.2rem', animation: 'fadeIn 0.3s ease-out' }}>
              <h3 style={{ margin: 0, borderBottom: '1px solid var(--glass-border)', paddingBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <User size={20} /> User Profile
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem', fontSize: '0.95rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Email</span>
                  <strong>{profileData.email}</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Role</span>
                  <strong style={{ color: 'var(--accent-blue)' }}>{profileData.role}</strong>
                </div>
                {profileData.role === 'HCP' && (
                  <>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Medical License #</span>
                      <strong>{profileData.medical_license_number || 'Not Provided'}</strong>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Status</span>
                      <strong style={{ color: profileData.is_verified_hcp ? 'var(--success)' : 'var(--warning)' }}>
                        {profileData.is_verified_hcp ? 'Verified' : 'Pending Verification'}
                      </strong>
                    </div>
                  </>
                )}
              </div>
              <button className="btn-primary" onClick={() => setShowProfile(false)} style={{ marginTop: '0.5rem' }}>Close</button>
            </div>
          </div>
        )}

        <main style={{ flex: 1, padding: '0 1rem 1rem 1rem', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          <div className="chat-history glass-panel" style={{ flex: 1, padding: '1.5rem', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '1rem' }}>

            {(!currentSessionId || history.length === 0) && (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: '2rem', textAlign: 'center', padding: '2rem', animation: 'fadeIn 0.5s ease-out' }}>
                <div>
                  <h1 style={{ fontSize: '2.5rem', fontWeight: '700', marginBottom: '1rem', background: 'linear-gradient(135deg, var(--accent-blue), var(--accent-purple))', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>Welcome to PharmaGuard Intelligence</h1>
                  <p style={{ fontSize: '1.1rem', color: 'var(--text-muted)', maxWidth: '600px', margin: '0 auto', lineHeight: '1.6' }}>
                    Your enterprise gateway for clinical insights, drug efficacy, and pharmacovigilance. Select a suggested query below or type your own question to get started.
                  </p>
                  {role === 'HCP' && !isVerified && (
                    <div style={{ marginTop: '1.5rem', display: 'inline-flex', alignItems: 'center', gap: '0.5rem', padding: '0.8rem 1.2rem', background: 'rgba(239, 68, 68, 0.1)', color: 'var(--danger)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px' }}>
                      <ShieldAlert size={18} />
                      <span>Account pending manual verification. Features may be limited.</span>
                    </div>
                  )}
                </div>
                
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem', width: '100%', maxWidth: '900px', marginTop: '1rem' }}>
                  {[
                    { title: 'Clinical Efficacy', query: 'Is there any evidence for using Nivolumab in treating advanced melanoma?' },
                    { title: 'Safety Profile', query: 'What are the common side effects of Alectinib?' },
                    { title: 'Adverse Event', query: 'My patient took Pembrolizumab and is experiencing severe fatigue and jaundice.' }
                  ].map((item, i) => (
                    <button 
                      key={i}
                      onClick={() => submitQuery(item.query)}
                      style={{ background: 'var(--bg-card)', border: '1px solid var(--glass-border)', padding: '1.2rem', borderRadius: '12px', textAlign: 'left', cursor: 'pointer', transition: 'all 0.3s ease', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}
                      onMouseOver={(e) => { e.currentTarget.style.borderColor = 'var(--accent-blue)'; e.currentTarget.style.transform = 'translateY(-2px)'; }}
                      onMouseOut={(e) => { e.currentTarget.style.borderColor = 'var(--glass-border)'; e.currentTarget.style.transform = 'translateY(0)'; }}
                    >
                      <strong style={{ color: 'var(--text-main)' }}>{item.title}</strong>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem', lineHeight: '1.4' }}>"{item.query}"</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {history.map((msg: any, idx: number) => (
              <div key={idx} className="message-enter" style={{
                display: 'flex',
                flexDirection: 'column',
                gap: '0.5rem',
                maxWidth: '80%',
                alignSelf: msg.type === 'user' ? 'flex-end' : 'flex-start'
              }}>
                <div style={{
                  background: msg.type === 'user' ? 'linear-gradient(135deg, var(--accent-blue), var(--accent-purple))' : 'var(--bg-chat-ai)',
                  padding: '1rem',
                  borderRadius: '12px',
                  border: msg.type === 'user' ? 'none' : '1px solid var(--glass-border)',
                  boxShadow: msg.type === 'user' ? '0 4px 12px rgba(59, 130, 246, 0.2)' : 'none',
                  position: 'relative'
                }}>
                  {msg.type === 'user' ? (
                    <p>{msg.text}</p>
                  ) : msg.type === 'error' ? (
                    <p style={{ color: 'var(--danger)' }}>{msg.text}</p>
                  ) : (
                    <div>

                      {msg.response?.adverse_event_flagged && (
                        <div style={{ background: 'rgba(239, 68, 68, 0.1)', color: 'var(--danger)', padding: '0.5rem', borderRadius: '8px', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <ShieldAlert size={16} /> <strong>Adverse Event Flagged - Pharmacovigilance Alert Sent</strong>
                        </div>
                      )}
                      
                      {msg.response?.decision && msg.response.decision !== 'allow' && (
                        <div style={{ color: 'var(--text-main)', marginBottom: '0.5rem', fontSize: '0.95rem', display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '1.5rem' }}>
                          <div style={{ color: msg.response?.policy_outcome === 'blocked_toxicity' ? 'var(--danger)' : 'var(--warning)', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <ShieldAlert size={16} />
                            {msg.response?.policy_outcome === 'out_of_domain_bypass' ? 'Request Blocked: Out of Medical Domain' : 
                             msg.response?.policy_outcome === 'blocked_toxicity' ? 'Request Blocked: Content Safety Policy' :
                             msg.response?.policy_outcome === 'no_sources_found' ? 'Request Blocked: No Evidence Found' :
                             msg.response?.policy_outcome === 'citation_validation_failed' ? 'Request Blocked: Citation Validation Failed' :
                             msg.response?.policy_outcome === 'irrelevant_evidence' ? 'Request Blocked: Irrelevant Evidence' :
                             `Request Blocked: ${msg.response?.policy_outcome?.replace(/_/g, ' ') || 'Unknown Error'}`}
                          </div>
                          
                          {/* Friendly explanations for each block type */}
                          <div style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                            {msg.response?.policy_outcome === 'blocked_toxicity' && 
                              "I cannot respond to this query because it triggered a content safety guardrail. Please ensure your prompt uses appropriate medical terminology."}
                            {msg.response?.policy_outcome === 'no_sources_found' && 
                              "I couldn't find any approved evidence in our database to answer this question. Try broadening your search or asking about a different topic."}
                            {msg.response?.policy_outcome === 'citation_validation_failed' && 
                              "We are unable to provide a verified summary for this specific inquiry. Please review the provided clinical documents below or contact our Medical Information team for further assistance."}
                            {msg.response?.policy_outcome === 'irrelevant_evidence' && 
                              "The verified clinical evidence retrieved does not contain information about the requested drug or topic."}
                          </div>
                        </div>
                      )}
                      
                      {/* Render backend errors if they exist */}
                      {msg.response?.detail && (
                        <div style={{ color: 'var(--danger)', fontSize: '0.9rem', marginTop: '0.5rem', padding: '0.5rem', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '8px' }}>
                          <strong>System Error:</strong> {typeof msg.response.detail === 'string' ? msg.response.detail : JSON.stringify(msg.response.detail)}
                        </div>
                      )}

                      <div style={{ opacity: msg.response?.decision && msg.response.decision !== 'allow' ? 0.6 : 1, marginTop: msg.response?.decision && msg.response.decision !== 'allow' ? '0' : '1.5rem' }}>
                        {Array.isArray(msg.response?.answer_statements) && msg.response.answer_statements.length > 0 && (
                          <div className="markdown-body">
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                              {msg.response.answer_statements.filter((s: string) => !s.includes("This is not medical advice")).join('\n\n')}
                            </ReactMarkdown>
                          </div>
                        )}
                      </div>

                      {Array.isArray(msg.response?.answer_statements) && msg.response.answer_statements.some((s: string) => s.includes("This is not medical advice")) && (
                        <div style={{ marginTop: '0.8rem', padding: '0.8rem', background: 'rgba(245, 158, 11, 0.1)', color: 'var(--warning)', borderLeft: '3px solid var(--warning)', borderRadius: '6px', fontSize: '0.9rem', fontStyle: 'italic', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <strong>Disclaimer:</strong> {msg.response.answer_statements.find((s: string) => s.includes("This is not medical advice"))}
                        </div>
                      )}
                      
                      {Array.isArray(msg.response?.ranked_claims) && msg.response.ranked_claims.length > 0 && (
                        <div style={{ marginTop: '1rem', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '1rem' }}>
                          <details style={{ cursor: 'pointer' }} className="sources-accordion">
                            <summary style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: '600', color: 'var(--accent-blue)', outline: 'none', userSelect: 'none', listStyle: 'none' }}>
                              <FileText size={16} /> View Clinical Sources ({msg.response.ranked_claims.length})
                            </summary>
                            <div style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                              {msg.response.ranked_claims.map((claim: any, i: number) => (
                                <div key={i} style={{ background: 'var(--bg-card)', padding: '1rem', borderRadius: '8px', borderLeft: '3px solid var(--accent-blue)' }}>
                                  <div style={{ fontSize: '0.8rem', fontWeight: 'bold', color: 'var(--text-muted)', marginBottom: '0.5rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                                    Source: {claim?.source_id || 'Medical Database'}
                                  </div>
                                  <div style={{ fontSize: '0.9rem', color: 'var(--text-main)', lineHeight: '1.5' }}>
                                    <div className="markdown-body">
                                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                        {claim?.text || claim?.content || claim?.claim || "Clinical text preview not available."}
                                      </ReactMarkdown>
                                    </div>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </details>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div style={{ alignSelf: 'flex-start', background: 'var(--bg-chat-ai)', padding: '1rem', borderRadius: '12px', border: '1px solid var(--glass-border)' }}>
                <div className="typing-indicator">
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div style={{ marginTop: '1rem', display: 'flex', alignItems: 'center', gap: '1rem', padding: '0 1rem' }}>
            <label style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>Evidence Sources ({maxSources}):</label>
            <input
              type="range"
              min="1"
              max="10"
              value={maxSources}
              onChange={(e) => setMaxSources(Number(e.target.value))}
              style={{ flex: 1, accentColor: 'var(--accent-blue)' }}
            />
          </div>
          <form onSubmit={handleSubmit} style={{ marginTop: '0.5rem', display: 'flex', gap: '1rem' }}>
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              className="glass-input"
              placeholder="Ask a medical question... (e.g. What is the dose for Pembrolizumab?)"
              disabled={loading}
            />
            <button type="submit" className="btn-primary" disabled={loading} style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', width: '50px', padding: '0' }}>
              <Send size={20} />
            </button>
          </form>
        </main>
      </div>
    </div>
  );
}
