-- Schéma minimal du squelette V-Ortho (SQLite).
-- Les contenus sensibles des notes sont chiffrés au niveau applicatif (voir crypto.py).
-- TODO (étapes suivantes) : pathologies, documents/OCR, journal d'accès, archivage avancé.

CREATE TABLE IF NOT EXISTS patients (
  id             INTEGER PRIMARY KEY,
  prenom         TEXT NOT NULL,
  nom            TEXT NOT NULL,
  date_naissance TEXT,
  notes_admin    TEXT,
  cree_le        TEXT,
  archive        INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sessions (
  id           INTEGER PRIMARY KEY,
  patient_id   INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  type         TEXT NOT NULL,            -- 'bilan' | 'seance' | 'smart' | 'libre'
  date_session TEXT
);

CREATE TABLE IF NOT EXISTS notes (
  id              INTEGER PRIMARY KEY,
  session_id      INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  source          TEXT,                  -- 'vocal' | 'texte'
  contenu_brut    TEXT,                  -- chiffré au repos
  contenu_formate TEXT,                  -- chiffré au repos
  template        TEXT,
  cree_le         TEXT
);

-- Prompts/gabarits personnalisés réutilisables (pas de donnée patient -> non chiffré)
CREATE TABLE IF NOT EXISTS custom_templates (
  id      INTEGER PRIMARY KEY,
  label   TEXT NOT NULL,
  gabarit TEXT NOT NULL,
  cree_le TEXT
);

-- Documents importés (PDF/images) + texte extrait (OCR). Original chiffré sur disque.
CREATE TABLE IF NOT EXISTS documents (
  id            INTEGER PRIMARY KEY,
  patient_id    INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  nom_fichier   TEXT NOT NULL,
  type_mime     TEXT,
  texte_extrait TEXT,            -- chiffré au repos
  methode       TEXT,            -- 'pdf-text' | 'ocr' | 'mixte'
  importe_le    TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_patient ON sessions(patient_id);
CREATE INDEX IF NOT EXISTS idx_notes_session   ON notes(session_id);
CREATE INDEX IF NOT EXISTS idx_documents_patient ON documents(patient_id);
