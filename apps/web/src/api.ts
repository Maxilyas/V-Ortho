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
export const getTemplates = (): Promise<Record<string, string>> => api("/templates");
export const formatNote = (body: {
  template: string; text: string; patient?: string; date?: string;
}): Promise<{ note: string; model: string }> =>
  api("/format", { method: "POST", body: JSON.stringify(body) });

// --- Déverrouillage ---
export const authStatus = (): Promise<{ initialized: boolean; unlocked: boolean }> =>
  api("/auth/status");
export const unlock = (passphrase: string) =>
  api("/auth/unlock", { method: "POST", body: JSON.stringify({ passphrase }) });
export const lock = () => api("/auth/lock", { method: "POST" });
