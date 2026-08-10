import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

const API_BASE = '/api';
const SEVERITY_ORDER = ['dispatch', 'notify', 'risk', 'monitor'];

export default function FeedPage() {
  const [incidents, setIncidents] = useState([]);
  const [filter, setFilter] = useState('all');

  const fetchIncidents = async () => {
    try {
      const res = await fetch(`${API_BASE}/incidents`);
      const data = await res.json();
      setIncidents(data);
    } catch (e) {
      console.error('Failed to fetch incidents');
    }
  };

  useEffect(() => {
    fetchIncidents();
    const interval = setInterval(fetchIncidents, 3000);
    return () => clearInterval(interval);
  }, []);

  const handleDismiss = async (id) => {
    try {
      await fetch(`${API_BASE}/dismiss/${id}`, { method: 'POST' });
      fetchIncidents();
    } catch (e) {
      console.error('Failed to dismiss');
    }
  };

  const filtered =
    filter === 'all'
      ? incidents
      : incidents.filter((inc) => inc.severity === filter);

  // Sort by severity order then by time
  const sorted = [...filtered].sort((a, b) => {
    const aIdx = SEVERITY_ORDER.indexOf(a.severity);
    const bIdx = SEVERITY_ORDER.indexOf(b.severity);
    if (aIdx !== bIdx) return aIdx - bIdx;
    return new Date(b.timestamp) - new Date(a.timestamp);
  });

  const severityCounts = incidents.reduce((acc, inc) => {
    acc[inc.severity] = (acc[inc.severity] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="feed-page">
      <div className="feed-header">
        <div className="feed-header-left">
          <h1>
            Incident Feed
            {incidents.length > 0 && (
              <span className="feed-count">{incidents.length}</span>
            )}
          </h1>
          <p>Review, verify, and dismiss AI-flagged security incidents.</p>
        </div>

        <div className="filter-group" id="severity-filters">
          <button
            className={`filter-btn ${filter === 'all' ? 'active' : ''}`}
            onClick={() => setFilter('all')}
          >
            All
          </button>
          {SEVERITY_ORDER.map((sev) => (
            <button
              key={sev}
              className={`filter-btn ${filter === sev ? 'active' : ''}`}
              onClick={() => setFilter(sev)}
            >
              {sev} {severityCounts[sev] ? `(${severityCounts[sev]})` : ''}
            </button>
          ))}
        </div>
      </div>

      <div className="incidents-grid">
        {sorted.map((inc) => (
          <div key={inc.id} className="incident-card" id={`incident-${inc.id}`}>
            <div className="incident-meta">
              <span className={`badge ${inc.severity}`}>{inc.severity}</span>
              <span className="incident-timestamp">
                {new Date(inc.timestamp).toLocaleString()}
              </span>
            </div>

            {inc.clip_url && (
              <div className="video-container">
                <video
                  controls
                  src={inc.clip_url}
                  preload="metadata"
                />
              </div>
            )}

            <div className="briefing">{inc.briefing}</div>

            <button
              className="btn btn-danger btn-sm"
              onClick={() => handleDismiss(inc.id)}
              style={{ alignSelf: 'flex-start', marginTop: 'auto' }}
              id={`dismiss-${inc.id}`}
            >
              Dismiss False Alarm
            </button>
          </div>
        ))}

        {sorted.length === 0 && (
          <div className="empty-state">
            <div className="empty-icon"></div>
            <h3>
              {filter === 'all'
                ? 'No Incidents Recorded'
                : `No ${filter} incidents`}
            </h3>
            <p>
              {incidents.length === 0
                ? <>Run a demo to start detecting incidents. <Link to="/demo" style={{ color: 'var(--accent)' }}>Try Demo</Link></>
                : 'Try a different severity filter.'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
