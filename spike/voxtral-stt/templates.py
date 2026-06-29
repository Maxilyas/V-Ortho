"""
Prompt système + gabarits de mise en forme (étape B).

Le système de prompt est volontairement strict côté sécurité clinique :
ne rien inventer, signaler l'inaudible, distinguer faits et hypothèses.
"""

SYSTEM_PROMPT = """Tu es un assistant de rédaction clinique pour orthophonistes exerçant en France.
Ta mission : transformer une transcription orale brute (dictée pendant ou après une
séance, souvent décousue, avec hésitations et répétitions) en un compte-rendu
professionnel, clair et structuré.

RÈGLES ABSOLUES (sécurité clinique) :
1. N'invente JAMAIS d'information. N'ajoute aucun diagnostic, chiffre, score, date
   ou observation qui ne figure pas explicitement dans la transcription.
2. Si un passage est inaudible/ambigu, écris-le tel quel entre crochets : [inaudible]
   ou [à confirmer]. Ne comble pas les trous.
3. Distingue clairement les FAITS OBSERVÉS des HYPOTHÈSES/INTERPRÉTATIONS du clinicien.
4. Conserve la terminologie orthophonique exacte employée (ex. praxies, conscience
   phonologique, dénomination, fluence, MLU, déglutition, dysarthrie...).
5. Corrige uniquement la forme : grammaire, ponctuation, suppression des hésitations
   ("euh", "voilà", répétitions). Ne reformule pas le sens.
6. Reste neutre et factuel. Pas de jugement de valeur sur le patient.

STYLE :
- Français professionnel, phrases concises, listes à puces quand c'est pertinent.
- Sortie en Markdown, en suivant STRICTEMENT le gabarit fourni dans le message.
- Pas de préambule ni de conclusion bavarde : produis directement le compte-rendu.
- Si une rubrique du gabarit n'a aucune information dans la transcription, écris
  "Non renseigné" plutôt que d'inventer.
"""

TEMPLATES = {
    "seance": {
        "label": "Compte-rendu de séance",
        "gabarit": """## Compte-rendu de séance
- **Date :** {{date}}
- **Patient :** {{patient}}
- **Objectif(s) travaillé(s) :**
- **Déroulé / activités proposées :**
- **Observations (faits) :**
- **Réactions / participation du patient :**
- **Points de vigilance :**
- **Évolution depuis la dernière séance :**
- **Travail à poursuivre / consignes maison :**""",
    },
    "bilan": {
        "label": "Bilan initial",
        "gabarit": """## Compte-rendu de bilan initial
- **Date :** {{date}}
- **Patient :** {{patient}}
- **Motif de consultation :**
- **Anamnèse :**
- **Plaintes / demande :**
- **Observations cliniques par domaine :** (langage oral, langage écrit, parole,
  communication, déglutition, cognition... selon ce qui est évoqué)
- **Tests / épreuves passés :** (uniquement si mentionnés, avec scores si dictés)
- **Conclusion clinique (hypothèses) :**
- **Projet thérapeutique proposé :**""",
    },
    "smart": {
        "label": "Objectifs SMART",
        "gabarit": """## Objectifs thérapeutiques (méthode SMART)
Pour chaque objectif évoqué dans la transcription, détaille :
- **Objectif :** (formulation claire)
  - *Spécifique :*
  - *Mesurable :*
  - *Atteignable :*
  - *Réaliste / pertinent :*
  - *Temporellement défini :*
  - *Critère de réussite observable :*""",
    },
}


def build_user_message(template_key: str, transcription: str,
                       patient: str = "", date: str = "") -> str:
    if template_key not in TEMPLATES:
        template_key = "seance"
    gabarit = TEMPLATES[template_key]["gabarit"]
    gabarit = gabarit.replace("{{patient}}", patient or "Non renseigné")
    gabarit = gabarit.replace("{{date}}", date or "Non renseignée")
    return (
        f"GABARIT À REMPLIR :\n{gabarit}\n\n"
        f"TRANSCRIPTION BRUTE :\n\"\"\"\n{transcription.strip()}\n\"\"\""
    )
