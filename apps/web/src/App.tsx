import { useEffect, useState } from "react";
import * as API from "./api";
import { Recorder } from "./audio";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

// --- Mini routeur par hash (#/, #/patient/:id, #/session/:id?pid=:pid) ---
function useHashRoute() {
  const [hash, setHash] = useState(location.hash || "#/");
  useEffect(() => {
    const f = () => setHash(location.hash || "#/");
    addEventListener("hashchange", f);
    return () => removeEventListener("hashchange", f);
  }, []);
  return hash;
}
const go = (h: string) => { location.hash = h; };
const today = () => new Date().toLocaleDateString("fr-FR");
const pdfFileName = (patient: string, date: string) =>
  `V-Ortho_${patient}_${date}`.replace(/[^\w.-]+/g, "_") + ".pdf";

function NoteMd({ text }: { text: string }) {
  if (!text) return null;
  return (
    <div className="md">
      <Markdown remarkPlugins={[remarkGfm]}>{text}</Markdown>
    </div>
  );
}

export function App() {
  const path = useHashRoute().replace(/^#/, "");
  const [auth, setAuth] = useState<{ initialized: boolean; unlocked: boolean } | null>(null);
  const refreshAuth = () =>
    API.authStatus().then(setAuth).catch(() => setAuth({ initialized: false, unlocked: false }));
  useEffect(() => { refreshAuth(); }, []);

  const mSession = path.match(/^\/session\/(\d+)/);
  const mPatient = path.match(/^\/patient\/(\d+)/);
  let view = <PatientsView />;
  if (mSession) {
    const pid = Number(new URLSearchParams(path.split("?")[1] || "").get("pid"));
    view = <SessionView sessionId={Number(mSession[1])} patientId={pid} />;
  } else if (mPatient) {
    view = <PatientView patientId={Number(mPatient[1])} />;
  }

  const doLock = async () => { await API.lock().catch(() => {}); refreshAuth(); };

  return (
    <div className="app">
      <header className="topbar">
        <span className="brand" onClick={() => go("/")}>🩺 V-Ortho</span>
        <span className="row" style={{ gap: 14 }}>
          <span className="local">● 100% local</span>
          {auth?.unlocked && <button className="rec" onClick={doLock}>🔒 Verrouiller</button>}
        </span>
      </header>
      <main className="wrap">
        {auth === null
          ? <p className="muted">Chargement…</p>
          : auth.unlocked
            ? view
            : <Unlock initialized={auth.initialized} onUnlocked={refreshAuth} />}
      </main>
    </div>
  );
}

function Unlock({ initialized, onUnlocked }: { initialized: boolean; onUnlocked: () => void }) {
  const [pass, setPass] = useState("");
  const [confirm, setConfirm] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    if (!pass) { setErr("Saisissez une phrase secrète."); return; }
    if (!initialized && pass !== confirm) { setErr("Les deux saisies diffèrent."); return; }
    setBusy(true);
    try {
      await API.unlock(pass);
      onUnlocked();
    } catch {
      setErr(initialized ? "Phrase secrète incorrecte." : "Échec du déverrouillage.");
    } finally { setBusy(false); }
  };

  return (
    <div className="unlock">
      <form className="card" onSubmit={submit}>
        <h1>{initialized ? "🔒 Déverrouiller" : "🔐 Créer votre phrase secrète"}</h1>
        <p className="muted small">
          {initialized
            ? "Saisissez votre phrase secrète pour accéder aux dossiers chiffrés."
            : "Cette phrase chiffre toutes vos données localement. Elle n'est stockée nulle part et ne peut pas être récupérée — notez-la précieusement."}
        </p>
        <input type="password" placeholder="Phrase secrète" value={pass} autoFocus
          onChange={(e) => setPass(e.target.value)} />
        {!initialized && (
          <input type="password" placeholder="Confirmer la phrase secrète" value={confirm}
            style={{ marginTop: 8 }} onChange={(e) => setConfirm(e.target.value)} />
        )}
        <button disabled={busy} style={{ marginTop: 12 }}>
          {initialized ? "Déverrouiller" : "Créer et déverrouiller"}
        </button>
        {err && <p className="err">{err}</p>}
      </form>
    </div>
  );
}

// --- Liste des patients ---
function PatientsView() {
  const [patients, setPatients] = useState<API.Patient[]>([]);
  const [prenom, setPrenom] = useState("");
  const [nom, setNom] = useState("");
  const load = () => API.getPatients().then(setPatients).catch(() => {});
  useEffect(() => { load(); }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nom.trim()) return;
    await API.createPatient({ prenom, nom });
    setPrenom(""); setNom(""); load();
  };

  return (
    <>
      <h1>Patients</h1>
      <form className="card row" onSubmit={add}>
        <input placeholder="Prénom" value={prenom} onChange={(e) => setPrenom(e.target.value)} />
        <input placeholder="Nom" value={nom} onChange={(e) => setNom(e.target.value)} />
        <button>+ Ajouter</button>
      </form>
      <div className="list">
        {patients.map((p) => (
          <div key={p.id} className="card item" onClick={() => go(`/patient/${p.id}`)}>
            <strong>{p.nom} {p.prenom}</strong>
            <span className="chev">›</span>
          </div>
        ))}
        {patients.length === 0 && <p className="muted">Aucun patient — ajoutez-en un.</p>}
      </div>
    </>
  );
}

// --- Dossier patient : séances ---
function PatientView({ patientId }: { patientId: number }) {
  const [patient, setPatient] = useState<API.Patient>();
  const [sessions, setSessions] = useState<API.Session[]>([]);
  const [type, setType] = useState("seance");
  useEffect(() => {
    API.getPatient(patientId).then(setPatient).catch(() => {});
    API.getSessions(patientId).then(setSessions).catch(() => {});
  }, [patientId]);

  const newSession = async () => {
    const s = await API.createSession(patientId, type);
    go(`/session/${s.id}?pid=${patientId}`);
  };

  return (
    <>
      <button className="back" onClick={() => go("/")}>← Patients</button>
      <h1>{patient ? `${patient.nom} ${patient.prenom}` : "…"}</h1>
      <div className="card row">
        <select value={type} onChange={(e) => setType(e.target.value)}>
          <option value="seance">Compte-rendu de séance</option>
          <option value="bilan">Bilan initial</option>
          <option value="smart">Objectifs SMART</option>
          <option value="libre">Note libre</option>
        </select>
        <button onClick={newSession}>+ Nouvelle séance</button>
      </div>
      <h2>Historique</h2>
      <div className="list">
        {sessions.map((s) => (
          <div key={s.id} className="card item" onClick={() => go(`/session/${s.id}?pid=${patientId}`)}>
            <span>{s.date_session}</span>
            <span className="tag">{s.type}</span>
          </div>
        ))}
        {sessions.length === 0 && <p className="muted">Aucune séance.</p>}
      </div>
      <DocumentsSection patientId={patientId} />
    </>
  );
}

function DocumentsSection({ patientId }: { patientId: number }) {
  const [docs, setDocs] = useState<API.Document[]>([]);
  const [importing, setImporting] = useState(false);
  const [err, setErr] = useState("");
  const load = () => API.getDocuments(patientId).then(setDocs).catch(() => {});
  useEffect(() => { load(); }, [patientId]);

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true); setErr("");
    try { await API.uploadDocument(patientId, file); load(); }
    catch (e: any) { setErr(e.message); }
    finally { setImporting(false); e.target.value = ""; }
  };

  const del = async (id: number) => {
    if (!window.confirm("Supprimer ce document ?")) return;
    await API.deleteDocument(id); load();
  };

  return (
    <>
      <div className="row between" style={{ marginTop: 28 }}>
        <h2 style={{ margin: 0 }}>Documents</h2>
        <label className="filebtn">
          {importing ? "⏳ Analyse…" : "📄 Importer (PDF / image)"}
          <input type="file" accept=".pdf,image/*" hidden onChange={onFile} disabled={importing} />
        </label>
      </div>
      {err && <p className="err">{err}</p>}
      <div className="list" style={{ marginTop: 10 }}>
        {docs.map((d) => (
          <div key={d.id} className="card">
            <div className="row between">
              <strong>📄 {d.nom_fichier}</strong>
              <span className="row" style={{ gap: 8 }}>
                <span className="tag">{d.methode}</span>
                <button className="rec" onClick={() => del(d.id)}>🗑️</button>
              </span>
            </div>
            {d.texte_extrait
              ? <details>
                  <summary className="muted small">Texte extrait ({d.texte_extrait.length} car.)</summary>
                  <pre className="note">{d.texte_extrait}</pre>
                </details>
              : <p className="muted small">Aucun texte extrait.</p>}
          </div>
        ))}
        {docs.length === 0 && <p className="muted">Aucun document importé.</p>}
      </div>
    </>
  );
}

// --- Séance : dictée / saisie / import audio -> mise en forme IA -> enregistrement ---
function SessionView({ sessionId, patientId }: { sessionId: number; patientId: number }) {
  const [raw, setRaw] = useState("");
  const [partial, setPartial] = useState("");
  const [recording, setRecording] = useState(false);
  const [rec, setRec] = useState<Recorder>();
  const [importing, setImporting] = useState(false);
  const [templates, setTemplates] = useState<API.Template[]>([]);
  const [templateKey, setTemplateKey] = useState("seance");
  const [customPrompt, setCustomPrompt] = useState("");
  const [formatted, setFormatted] = useState("");
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState("");
  const [err, setErr] = useState("");
  const [notes, setNotes] = useState<API.Note[]>([]);
  const [patientName, setPatientName] = useState("");

  const loadNotes = () => API.getNotes(sessionId).then(setNotes).catch(() => {});
  const loadTemplates = () => API.getTemplates().then(setTemplates).catch(() => {});
  useEffect(() => {
    loadNotes(); loadTemplates();
    API.getPatient(patientId).then((p) => setPatientName(`${p.nom} ${p.prenom}`)).catch(() => {});
  }, [sessionId]);

  const exportPdf = async (markdown: string, dateStr: string) => {
    const blob = await API.exportPdf({ markdown, patient: patientName, date: dateStr });
    API.downloadBlob(blob, pdfFileName(patientName || "note", dateStr));
  };

  const selected = templates.find((t) => t.key === templateKey);
  const adhoc = templateKey === "adhoc";
  const gabarit = adhoc ? customPrompt : (selected?.gabarit ?? "");

  const startRec = async () => {
    setErr("");
    const r = new Recorder(
      (t) => setPartial(t),
      (t) => { setRaw((p) => (p ? p + " " : "") + t); setPartial(""); },
      (t) => setInfo(t),
      (e) => setErr(e),
    );
    try { await r.start(); setRec(r); setRecording(true); }
    catch (e: any) { setErr(e.message); }
  };
  const stopRec = async () => { await rec?.stop(); setRecording(false); setPartial(""); };

  const onAudio = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true); setErr(""); setInfo(`Transcription de « ${file.name} »…`);
    try {
      const r = await API.transcribeAudio(file);
      setRaw((p) => (p ? p + " " : "") + r.text);
      setInfo(`Fichier « ${file.name} » transcrit.`);
    } catch (e: any) {
      setErr("Transcription audio échouée : " + e.message); setInfo("");
    } finally { setImporting(false); e.target.value = ""; }
  };

  const doFormat = async () => {
    if (!raw.trim()) { setErr("Aucun texte à mettre en forme."); return; }
    if (adhoc && !customPrompt.trim()) { setErr("Écrivez votre prompt personnalisé."); return; }
    setBusy(true); setErr(""); setFormatted("⏳ Génération en cours…");
    try {
      const r = await API.formatNote({ gabarit, template: templateKey, text: raw });
      setFormatted(r.note);
    } catch (e: any) { setErr(e.message); setFormatted(""); }
    finally { setBusy(false); }
  };

  const savePrompt = async () => {
    if (!customPrompt.trim()) return;
    const label = window.prompt("Nom de ce prompt (pour le réutiliser) :");
    if (!label) return;
    const t = await API.createTemplate(label, customPrompt);
    await loadTemplates();
    setTemplateKey(`custom:${t.id}`);
  };

  const deletePrompt = async () => {
    if (!selected || selected.builtin || selected.id == null) return;
    if (!window.confirm(`Supprimer le prompt « ${selected.label} » ?`)) return;
    await API.deleteTemplate(selected.id);
    await loadTemplates();
    setTemplateKey("seance");
  };

  const save = async () => {
    await API.createNote({
      session_id: sessionId, source: recording ? "vocal" : "texte",
      contenu_brut: raw, contenu_formate: formatted, template: selected?.label ?? templateKey,
    });
    setRaw(""); setFormatted(""); setInfo(""); loadNotes();
  };

  return (
    <>
      <button className="back" onClick={() => go(`/patient/${patientId}`)}>← Dossier</button>
      <h1>Séance</h1>
      <div className="grid2">
        <div className="card">
          <div className="row between">
            <strong>Saisie</strong>
            <span className="row" style={{ gap: 8 }}>
              <label className="filebtn">
                {importing ? "⏳ Transcription…" : "📁 Importer un audio"}
                <input type="file" accept="audio/*" hidden onChange={onAudio} disabled={importing} />
              </label>
              <button className={recording ? "rec on" : "rec"} onClick={recording ? stopRec : startRec}>
                {recording ? "⏹️ Stop" : "🎙️ Dicter"}
              </button>
            </span>
          </div>
          <textarea value={raw} onChange={(e) => setRaw(e.target.value)}
            placeholder="Dictez, importez un audio, ou tapez la séance…" />
          {partial && <p className="partial">{partial}</p>}
          {info && <p className="muted small">{info}</p>}

          <label className="small muted" style={{ display: "block", marginTop: 10 }}>Mise en forme</label>
          <div className="row">
            <select value={templateKey} onChange={(e) => setTemplateKey(e.target.value)}>
              {templates.map((t) => (
                <option key={t.key} value={t.key}>{t.builtin ? "" : "★ "}{t.label}</option>
              ))}
              <option value="adhoc">✏️ Prompt personnalisé…</option>
            </select>
            <button onClick={doFormat} disabled={busy}>✨ Mettre en forme via IA</button>
          </div>
          {adhoc && (
            <>
              <textarea value={customPrompt} onChange={(e) => setCustomPrompt(e.target.value)}
                placeholder="Décrivez la mise en forme voulue (ex. « Résume en 5 points clés et liste les exercices à refaire à la maison »)…"
                style={{ minHeight: 90 }} />
              <button className="rec" onClick={savePrompt} style={{ marginTop: 8 }}>💾 Enregistrer ce prompt</button>
            </>
          )}
          {selected && !selected.builtin && (
            <button className="rec" onClick={deletePrompt} style={{ marginTop: 8 }}>🗑️ Supprimer ce prompt</button>
          )}
          {err && <p className="err">{err}</p>}
        </div>
        <div className="card">
          <div className="row between">
            <strong>Compte-rendu <em>(brouillon à valider)</em></strong>
            {formatted && !busy && (
              <span className="row" style={{ gap: 8 }}>
                <button className="rec" onClick={() => exportPdf(formatted, today())}>📄 PDF</button>
                <button onClick={save}>💾 Enregistrer</button>
              </span>
            )}
          </div>
          <div>{busy ? <p className="muted">{formatted}</p> : <NoteMd text={formatted} />}</div>
        </div>
      </div>
      <h2>Notes enregistrées</h2>
      <div className="list">
        {notes.map((n) => <SavedNote key={n.id} note={n} patientName={patientName} onSaved={loadNotes} />)}
        {notes.length === 0 && <p className="muted">Aucune note enregistrée.</p>}
      </div>
    </>
  );
}

function SavedNote({ note, patientName, onSaved }: { note: API.Note; patientName: string; onSaved: () => void }) {
  const original = note.contenu_formate || note.contenu_brut;
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(original);
  const [busy, setBusy] = useState(false);

  const save = async () => {
    setBusy(true);
    try { await API.updateNote(note.id, text); setEditing(false); onSaved(); }
    finally { setBusy(false); }
  };
  const exportPdf = async () => {
    const blob = await API.exportPdf({ markdown: original, patient: patientName, date: note.cree_le });
    API.downloadBlob(blob, pdfFileName(patientName || "note", note.cree_le));
  };

  return (
    <div className="card">
      <div className="row between">
        <div className="muted small">{note.cree_le} · {note.source} · {note.template}</div>
        {!editing
          ? <span className="row" style={{ gap: 8 }}>
              <button className="rec" onClick={exportPdf}>📄 PDF</button>
              <button className="rec" onClick={() => { setText(original); setEditing(true); }}>✏️ Éditer</button>
            </span>
          : <span className="row" style={{ gap: 8 }}>
              <button onClick={save} disabled={busy}>💾 Enregistrer</button>
              <button className="rec" onClick={() => setEditing(false)}>Annuler</button>
            </span>}
      </div>
      {editing
        ? <textarea value={text} onChange={(e) => setText(e.target.value)} />
        : <NoteMd text={original} />}
    </div>
  );
}
