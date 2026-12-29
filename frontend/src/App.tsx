import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { api } from './api';
import type { Asset, AssetDocument, DashboardSummary, Inspection } from './types';

const emptySummary: DashboardSummary = {
  total_assets: 0, active_assets: 0, high_risk_assets: 0,
  scheduled_inspections: 0, flagged_inspections: 0,
  completed_inspections: 0, documents: 0,
};

function label(value: string): string {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function App() {
  const [summary, setSummary] = useState(emptySummary);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selected, setSelected] = useState<Asset | null>(null);
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [documents, setDocuments] = useState<AssetDocument[]>([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [risk, setRisk] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);

  const loadAssets = useCallback(async () => {
    const params = new URLSearchParams();
    if (search.trim()) params.set('search', search.trim());
    if (status) params.set('status', status);
    if (risk) params.set('risk_level', risk);
    const [nextSummary, nextAssets] = await Promise.all([api.summary(), api.assets(params)]);
    setSummary(nextSummary);
    setAssets(nextAssets);
    setSelected((current) =>
      nextAssets.find((asset) => asset.id === current?.id) ?? nextAssets[0] ?? null,
    );
  }, [search, status, risk]);

  useEffect(() => {
    setLoading(true);
    loadAssets()
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [loadAssets]);

  useEffect(() => {
    if (!selected) {
      setInspections([]);
      setDocuments([]);
      return;
    }
    Promise.all([api.inspections(selected.id), api.documents(selected.id)])
      .then(([nextInspections, nextDocuments]) => {
        setInspections(nextInspections);
        setDocuments(nextDocuments);
      })
      .catch((err: Error) => setError(err.message));
  }, [selected]);

  const cards = useMemo(() => [
    ['Total assets', summary.total_assets],
    ['Active assets', summary.active_assets],
    ['High-risk assets', summary.high_risk_assets],
    ['Scheduled inspections', summary.scheduled_inspections],
    ['Flagged inspections', summary.flagged_inspections],
    ['Documents', summary.documents],
  ], [summary]);

  async function handleCreateAsset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(''); setNotice('');
    const form = new FormData(event.currentTarget);
    try {
      const asset = await api.createAsset(Object.fromEntries(
        [...form.entries()].map(([key, value]) => [key, String(value)]),
      ));
      event.currentTarget.reset();
      setNotice(`Asset ${asset.tag} created.`);
      await loadAssets();
      setSelected(asset);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create asset');
    }
  }

  async function handleCreateInspection(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    setError(''); setNotice('');
    const form = new FormData(event.currentTarget);
    try {
      await api.createInspection(selected.id, {
        title: String(form.get('title') ?? ''),
        inspector: String(form.get('inspector') ?? ''),
        status: String(form.get('status') ?? 'scheduled'),
      });
      event.currentTarget.reset();
      setInspections(await api.inspections(selected.id));
      setSummary(await api.summary());
      setNotice('Inspection added.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add inspection');
    }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    const input = event.currentTarget.elements.namedItem('file') as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    setError(''); setNotice('');
    try {
      await api.uploadDocument(selected.id, file);
      event.currentTarget.reset();
      setDocuments(await api.documents(selected.id));
      setSummary(await api.summary());
      setNotice('Document uploaded.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    }
  }

  async function changeInspectionStatus(inspection: Inspection, nextStatus: string) {
    try {
      await api.updateInspectionStatus(inspection.id, nextStatus);
      if (selected) setInspections(await api.inspections(selected.id));
      setSummary(await api.summary());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update inspection');
    }
  }

  return (
    <main>
      <header className="hero">
        <div>
          <p className="eyebrow">Full-stack portfolio project</p>
          <h1>Asset Inspection Hub</h1>
          <p>Track industrial assets, inspection workflows, findings, and supporting documents.</p>
        </div>
        <span className="stack">Python · FastAPI · React · TypeScript · GCS-ready storage</span>
      </header>

      {error && <div className="alert error" role="alert">{error}</div>}
      {notice && <div className="alert success" role="status">{notice}</div>}

      <section className="cards" aria-label="Dashboard summary">
        {cards.map(([title, value]) => (
          <article className="card" key={title}>
            <span>{title}</span>
            <strong>{value}</strong>
          </article>
        ))}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>Assets</h2>
          <div className="filters">
            <input aria-label="Search assets" placeholder="Search tag, name, type, or location"
              value={search} onChange={(event) => setSearch(event.target.value)} />
            <select aria-label="Filter by status" value={status}
              onChange={(event) => setStatus(event.target.value)}>
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="maintenance">Maintenance</option>
              <option value="retired">Retired</option>
            </select>
            <select aria-label="Filter by risk" value={risk}
              onChange={(event) => setRisk(event.target.value)}>
              <option value="">All risk levels</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>
        </div>

        {loading ? <p>Loading assets…</p> : assets.length === 0 ? (
          <p>No assets match the current filters.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Tag</th><th>Asset</th><th>Location</th><th>Status</th><th>Risk</th></tr></thead>
              <tbody>
                {assets.map((asset) => (
                  <tr key={asset.id} className={selected?.id === asset.id ? 'selected' : ''}
                    onClick={() => setSelected(asset)}>
                    <td><strong>{asset.tag}</strong></td>
                    <td>{asset.name}<small>{asset.asset_type}</small></td>
                    <td>{asset.location}</td>
                    <td><span className={`pill ${asset.status}`}>{label(asset.status)}</span></td>
                    <td><span className={`pill risk-${asset.risk_level}`}>{label(asset.risk_level)}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="grid">
        <form className="panel form" onSubmit={handleCreateAsset}>
          <h2>Add asset</h2>
          <label>Tag<input name="tag" required placeholder="PIPE-1002" /></label>
          <label>Name<input name="name" required placeholder="South Segment Pipeline" /></label>
          <label>Type<input name="asset_type" required placeholder="Pipeline" /></label>
          <label>Location<input name="location" required placeholder="Austin Yard A" /></label>
          <label>Status<select name="status"><option value="active">Active</option>
            <option value="maintenance">Maintenance</option><option value="retired">Retired</option></select></label>
          <label>Risk<select name="risk_level"><option value="low">Low</option>
            <option value="medium">Medium</option><option value="high">High</option>
            <option value="critical">Critical</option></select></label>
          <button type="submit">Create asset</button>
        </form>

        <div className="panel">
          <h2>{selected ? `${selected.tag} details` : 'Asset details'}</h2>
          {selected ? (
            <>
              <p>{selected.description ?? 'No description provided.'}</p>
              <h3>Inspections</h3>
              {inspections.length === 0 ? <p>No inspections yet.</p> : (
                <ul className="list">
                  {inspections.map((inspection) => (
                    <li key={inspection.id}>
                      <div><strong>{inspection.title}</strong>
                        <small>{inspection.inspector} · {label(inspection.status)}</small>
                        {inspection.findings && <p>{inspection.findings}</p>}</div>
                      <select aria-label={`Update ${inspection.title} status`}
                        value={inspection.status}
                        onChange={(event) => changeInspectionStatus(inspection, event.target.value)}>
                        <option value="scheduled">Scheduled</option>
                        <option value="in_progress">In progress</option>
                        <option value="completed">Completed</option>
                        <option value="flagged">Flagged</option>
                        <option value="cancelled">Cancelled</option>
                      </select>
                    </li>
                  ))}
                </ul>
              )}
              <form className="inline-form" onSubmit={handleCreateInspection}>
                <input name="title" required placeholder="Inspection title" />
                <input name="inspector" required placeholder="Inspector" />
                <select name="status"><option value="scheduled">Scheduled</option>
                  <option value="in_progress">In progress</option>
                  <option value="flagged">Flagged</option></select>
                <button type="submit">Add inspection</button>
              </form>

              <h3>Documents</h3>
              {documents.length === 0 ? <p>No documents uploaded.</p> : (
                <ul className="list">
                  {documents.map((document) => (
                    <li key={document.id}>
                      <span>{document.filename}<small>
                        {(document.size_bytes / 1024).toFixed(1)} KB · {document.storage_backend}
                      </small></span>
                      <a href={`/api/documents/${document.id}/download`}>Download</a>
                    </li>
                  ))}
                </ul>
              )}
              <form className="inline-form" onSubmit={handleUpload}>
                <input name="file" type="file" required
                  accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.csv" />
                <button type="submit">Upload document</button>
              </form>
            </>
          ) : <p>Select an asset to view inspections and documents.</p>}
        </div>
      </section>
    </main>
  );
}
