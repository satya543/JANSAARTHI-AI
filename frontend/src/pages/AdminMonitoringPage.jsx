import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Coins,
  Cpu,
  Database,
  LogOut,
  RefreshCw,
  Server,
  ShieldCheck,
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { adminMonitoringService } from '../services/domainServices';
import { useAuth } from '../context/AuthContext';

export default function AdminMonitoringPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [windowFilter, setWindowFilter] = useState('24h');
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [overview, setOverview] = useState(null);
  const [requests, setRequests] = useState([]);
  const [tokens, setTokens] = useState(null);
  const [costs, setCosts] = useState(null);
  const [services, setServices] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState('');
  const [lastUpdated, setLastUpdated] = useState('');

  const loadAll = useCallback(async () => {
    setError('');
    try {
      const [ov, reqs, tok, cst, svc, alrt] = await Promise.all([
        adminMonitoringService.getOverview(windowFilter),
        adminMonitoringService.getRequests({ limit: 30 }),
        adminMonitoringService.getTokens(),
        adminMonitoringService.getCosts(),
        adminMonitoringService.getServices(),
        adminMonitoringService.getAlerts(),
      ]);
      setOverview(ov);
      setRequests(reqs.items || []);
      setTokens(tok);
      setCosts(cst);
      setServices(svc.services || []);
      setAlerts(alrt.items || []);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (err) {
      setError(err?.message || 'Unable to fetch monitoring telemetry. Ensure admin session is active.');
    }
  }, [windowFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(loadAll, 30000);
    return () => clearInterval(id);
  }, [autoRefresh, loadAll]);

  const handleAlertAction = async (id, action) => {
    if (action === 'ack') await adminMonitoringService.acknowledgeAlert(id);
    if (action === 'resolve') await adminMonitoringService.resolveAlert(id);
    loadAll();
  };

  return (
    <div className="min-h-screen flex bg-[#F7F5ED] text-[#202B28]">
      <aside className="hidden md:flex w-64 flex-col justify-between border-r border-[#173A32]/12 bg-[#173A32] p-5 text-[#F7F5ED]">
        <div className="space-y-6">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#C7A96B]">
              JANSAARTHI-AI Ops
            </span>
            <h2 className="font-display text-2xl">Admin Monitor</h2>
            <p className="text-xs text-[#DCE8D8] mt-1">{user?.email || 'Administrator'}</p>
          </div>
          <nav className="space-y-1.5 text-sm">
            <a href="#overview" className="block rounded-xl bg-[#245B4A] px-3 py-2 font-medium">Overview &amp; KPIs</a>
            <a href="#tokens" className="block rounded-xl px-3 py-2 text-[#DCE8D8] hover:bg-[#245B4A]/60">Gemini Tokens &amp; Cost</a>
            <a href="#endpoints" className="block rounded-xl px-3 py-2 text-[#DCE8D8] hover:bg-[#245B4A]/60">API &amp; Request Logs</a>
            <a href="#services" className="block rounded-xl px-3 py-2 text-[#DCE8D8] hover:bg-[#245B4A]/60">Service Health &amp; Alerts</a>
          </nav>
        </div>
        <div className="space-y-2 border-t border-white/15 pt-4 text-xs">
          <Link to="/dashboard" className="block text-[#DCE8D8] hover:text-white">Citizen Workspace</Link>
          <button
            type="button"
            onClick={() => {
              logout();
              navigate('/admin/login');
            }}
            className="inline-flex items-center gap-1.5 text-[#C7A96B] hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      <main className="flex-1 p-5 sm:p-8 space-y-6 overflow-y-auto">
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#173A32]/12 bg-white p-5">
          <div>
            <h1 className="font-display text-3xl text-[#173A32]">Platform Observability Console</h1>
            <p className="text-xs text-[#52605B]">
              Prometheus + Grafana Cloud • Last updated: {lastUpdated || '—'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <select
              aria-label="Time window"
              value={windowFilter}
              onChange={(e) => setWindowFilter(e.target.value)}
              className="rounded-xl border border-[#173A32]/20 bg-[#F7F5ED] px-3 py-1.5 text-xs font-semibold"
            >
              {['15m', '1h', '24h', '7d', '30d'].map((w) => (
                <option key={w} value={w}>Last {w}</option>
              ))}
            </select>
            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-[#52605B]">
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
              />
              Auto-refresh (30s)
            </label>
            <button
              type="button"
              onClick={loadAll}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#173A32] px-4 py-1.5 text-xs font-semibold text-white"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          </div>
        </div>

        {error && (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
            {error}
          </div>
        )}

        {/* Overview KPIs */}
        <section id="overview" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: 'Total API Requests', val: overview?.total_requests ?? '—', icon: Activity },
            { label: 'Failed Requests', val: overview?.failed_requests ?? '—', icon: AlertTriangle },
            { label: 'Avg / P95 Latency', val: overview ? `${overview.avg_response_time_ms} / ${overview.p95_response_time_ms} ms` : '—', icon: Cpu },
            { label: 'Total Tokens Consumed', val: overview?.total_tokens_consumed ?? '—', icon: Coins },
          ].map((kpi) => {
            const Icon = kpi.icon;
            return (
              <div key={kpi.label} className="rounded-2xl border border-[#173A32]/12 bg-white p-5">
                <div className="flex items-center justify-between text-xs font-semibold text-[#52605B]">
                  <span>{kpi.label}</span>
                  <Icon className="h-4 w-4 text-[#245B4A]" />
                </div>
                <p className="mt-2 font-display text-3xl text-[#173A32]">{kpi.val}</p>
              </div>
            );
          })}
        </section>

        {/* Gemini Token & Cost Analytics */}
        <section id="tokens" className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-[#173A32]/12 bg-white p-6 space-y-4">
            <h2 className="font-bold text-[#173A32]">Gemini Token Usage by Model</h2>
            <p className="text-xs text-[#52605B]">
              Actual Provider Tokens: {tokens?.actual_provider_tokens ?? 0} • Estimated: {tokens?.estimated_tokens ?? 0}
            </p>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={tokens?.by_model || []}>
                  <XAxis dataKey="model" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="input_tokens" fill="#173A32" name="Input Tokens" />
                  <Bar dataKey="output_tokens" fill="#C7A96B" name="Output Tokens" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-2xl border border-[#173A32]/12 bg-white p-6 space-y-4">
            <h2 className="font-bold text-[#173A32]">Cost Analytics (Configurable Pricing)</h2>
            <p className="font-display text-4xl text-[#173A32]">
              ${costs?.estimated_total_usd?.toFixed?.(4) ?? '0.0000'} USD
            </p>
            <p className="text-xs text-[#52605B]">
              Pricing Version: {costs?.pricing_version || 'configured_v1'} • Unknown Cost Events: {costs?.unknown_cost_events ?? 0}
            </p>
            <div className="rounded-xl bg-[#F7F5ED] p-3 text-xs space-y-1">
              {Object.entries(costs?.pricing_table || {}).map(([model, rates]) => (
                <div key={model} className="flex justify-between">
                  <span className="font-semibold text-[#173A32]">{model}</span>
                  <span>In: ${rates.input_per_1m}/1M • Out: ${rates.output_per_1m}/1M</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Service Health & Alerts */}
        <section id="services" className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-[#173A32]/12 bg-white p-6 space-y-3">
            <h2 className="flex items-center gap-2 font-bold text-[#173A32]">
              <Server className="h-4 w-4 text-[#245B4A]" /> Infrastructure &amp; Service Health
            </h2>
            {services.map((s) => (
              <div key={s.name} className="flex items-center justify-between rounded-xl bg-[#F7F5ED] px-4 py-2.5 text-sm">
                <span className="font-medium">{s.name}</span>
                <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#245B4A]">
                  <ShieldCheck className="h-3.5 w-3.5" /> {s.status}
                </span>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border border-[#173A32]/12 bg-white p-6 space-y-3">
            <h2 className="flex items-center gap-2 font-bold text-[#173A32]">
              <Database className="h-4 w-4 text-[#245B4A]" /> Active Monitoring Alerts
            </h2>
            {alerts.length === 0 ? (
              <p className="text-sm text-[#52605B]">No active alerts recorded.</p>
            ) : (
              alerts.map((a) => (
                <div key={a.id} className="rounded-xl border border-[#173A32]/12 bg-[#F7F5ED] p-3 text-xs space-y-2">
                  <div className="flex justify-between font-bold text-[#173A32]">
                    <span>{a.title}</span>
                    <span className="uppercase">{a.status}</span>
                  </div>
                  <p className="text-[#52605B]">{a.message}</p>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => handleAlertAction(a.id, 'ack')} className="rounded-full bg-white px-2.5 py-1 border border-[#173A32]/20">
                      Acknowledge
                    </button>
                    <button type="button" onClick={() => handleAlertAction(a.id, 'resolve')} className="inline-flex items-center gap-1 rounded-full bg-[#173A32] px-2.5 py-1 text-white">
                      <CheckCircle2 className="h-3 w-3" /> Resolve
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Sanitized Request Logs */}
        <section id="endpoints" className="rounded-2xl border border-[#173A32]/12 bg-white p-6 space-y-3">
          <h2 className="font-bold text-[#173A32]">Recent API Requests (PII &amp; Secrets Redacted)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#173A32]/12 text-[#52605B]">
                  <th className="py-2 pr-3">Method</th>
                  <th className="py-2 pr-3">Endpoint</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Latency</th>
                  <th className="py-2">Correlation ID</th>
                </tr>
              </thead>
              <tbody>
                {requests.map((r, idx) => (
                  <tr key={`${r.request_id}-${idx}`} className="border-b border-[#173A32]/6">
                    <td className="py-2 pr-3 font-semibold">{r.method}</td>
                    <td className="py-2 pr-3">{r.endpoint}</td>
                    <td className="py-2 pr-3">{r.status_code}</td>
                    <td className="py-2 pr-3">{r.latency_ms} ms</td>
                    <td className="py-2 font-mono text-[11px] text-[#52605B]">{r.correlation_id || r.request_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
