// Client REST du moteur local. En dev, Vite proxifie /api -> 127.0.0.1:8008.
async function api(path: string, opts: RequestInit = {}) {
  const r = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!r.ok) throw new Error(`${r.status} — ${await r.text()}`);
  return r.json();
}

export type Patient = { id: number; prenom: string; nom: string; date_naissance?: string };
export type Session = { id: number; patient_id: number; type: string; date_session: string };
export type Note = {
  id: number; session_id: number; source: string;
  contenu_brut: string; contenu_formate: string; template: string; cree_le: string;
};

export const getPatients = (): Promise<Patient[]> => api("/patients");
export const createPatient = (p: Partial<Patient>): Promise<Patient> =>
  api("/patients", { method: "POST", body: JSON.stringify(p) });
export const getPatient = (id: number): Promise<Patient> => api(`/patients/${id}`);
export const getSessions = (pid: number): Promise<Session[]> => api(`/patients/${pid}/sessions`);
export const createSession = (patient_id: number, type: string): Promise<Session> =>
  api("/sessions", { method: "POST", body: JSON.stringify({ patient_id, type }) });
export const getNotes = (sid: number): Promise<Note[]> => api(`/sessions/${sid}/notes`);
export const createNote = (n: Partial<Note>): Promise<Note> =>
  api("/notes", { method: "POST", body: JSON.stringify(n) });
export type Template = { key: string; label: string; gabarit: string; builtin: boolean; id?: number };
export const getTemplates = (): Promise<Template[]> => api("/templates");
export const createTemplate = (label: string, gabarit: string): Promise<{ id: number; label: string; gabarit: string }> =>
  api("/templates", { method: "POST", body: JSON.stringify({ label, gabarit }) });
export const deleteTemplate = (id: number) => api(`/templates/${id}`, { method: "DELETE" });

export const formatNote = (body: {
  gabarit?: string; template?: string; text: string; patient?: string; date?: string;
}): Promise<{ note: string; model: string }> =>
  api("/format", { method: "POST", body: JSON.stringify(body) });

export const updateNote = (id: number, contenu_formate: string): Promise<Note> =>
  api(`/notes/${id}`, { method: "PUT", body: JSON.stringify({ contenu_formate }) });

// Upload brut d'un fichier audio -> transcription
export async function transcribeAudio(file: File): Promise<{ text: string }> {
  const r = await fetch("/api/transcribe", { method: "POST", body: file });
  if (!r.ok) throw new Error(`${r.status} — ${await r.text()}`);
  return r.json();
}

// --- Documents (OCR) ---
export type Document = {
  id: number; patient_id: number; nom_fichier: string; type_mime: string;
  texte_extrait: string; methode: string; importe_le: string;
};
export const getDocuments = (pid: number): Promise<Document[]> => api(`/patients/${pid}/documents`);
export async function uploadDocument(pid: number, file: File): Promise<Document> {
  const r = await fetch(`/api/patients/${pid}/documents`, {
    method: "POST", body: file,
    headers: { "X-Filename": encodeURIComponent(file.name) },
  });
  if (!r.ok) throw new Error(`${r.status} — ${await r.text()}`);
  return r.json();
}
export const deleteDocument = (id: number) => api(`/documents/${id}`, { method: "DELETE" });

// --- Export PDF ---
export async function exportPdf(body: { markdown: string; title?: string; patient?: string; date?: string }): Promise<Blob> {
  const r = await fetch("/api/export/pdf", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${r.status} — ${await r.text()}`);
  return r.blob();
}
export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// --- Déverrouillage ---
export const authStatus = (): Promise<{ initialized: boolean; unlocked: boolean }> =>
  api("/auth/status");
export const unlock = (passphrase: string) =>
  api("/auth/unlock", { method: "POST", body: JSON.stringify({ passphrase }) });
export const lock = () => api("/auth/lock", { method: "POST" });
