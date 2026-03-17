"""
AGENT 3 — Context & Intent Understanding
Output : agent3_output.json
"""

import json
import os
import re
import pathlib

from dotenv import load_dotenv
from openai import OpenAI

# Charge les variables d'environnement depuis un fichier .env (facultatif)
# (permet de lancer le script depuis un répertoire différent)
dot_env_path = pathlib.Path(__file__).parent / ".env"
load_dotenv(dot_env_path)

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────

# Clé API (doit être set via variable d'env ou fichier .env)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://openrouter.ai/api/v1").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

if not OPENAI_API_KEY:
    raise SystemExit(
        "[ERREUR] Clé API OpenAI/OpenRouter manquante. Définissez la variable d'environnement OPENAI_API_KEY."
    )

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)

# ─────────────────────────────────────────────────────────────────────────────
# Chemins
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR   = pathlib.Path(__file__).parent
AGENT1_OUT = BASE_DIR / "agent1_output.json"
AGENT2_OUT = BASE_DIR / "agent2_output.json"
AGENT3_OUT = BASE_DIR / "agent3_output.json"

# ─────────────────────────────────────────────────────────────────────────────
# Prompt
# ─────────────────────────────────────────────────────────────────────────────

PROMPT_TEMPLATE = """\
Tu es un expert en analyse d'emails automobiles du service après-vente.
Analyse le texte suivant et retourne UNIQUEMENT ce JSON, sans markdown, sans backticks :

{{
  "intent":      "<Réclamation garantie | Défaut moteur | Suivi SAV | Demande information | Autre>",
  "vin":         "<VIN 17 caractères ou null>",
  "VIR":         "<Vehicle Inspection Report Format constructeur ou null>",
  "license_plate": "<Plaque d'immatriculation ou null>",
  "modele":      "<Marque + modèle ou null>",
  "kilometrage": "<kilométrage avec unité ex: 35 000 km, ou null>",
  "annee":       "<Année du véhicule ou null>",
  "type_panne":  "<description courte de la panne ou null>",
  "urgence":     "<Haute | Moyenne | Faible>"
}}

Règles urgence :
- Haute   : immobilisé, urgent, ne démarre plus, danger
- Moyenne : voyant allumé, bruit anormal, garantie
- Faible  : question, information, devis, rendez-vous

=== CONTENU ===
{merged_text}
=== FIN ===
"""

# ─────────────────────────────────────────────────────────────────────────────
# Fonctions
# ─────────────────────────────────────────────────────────────────────────────

def merge_inputs(cleaned_text: str, ocr_data: dict) -> str:
    base = (cleaned_text or "").strip()
    if not ocr_data:
        return base
    renamed = {
        k: v
        for k, v in ocr_data.items()
        if k != "image_description"
    }
    ocr_text = "\n".join(f"{k} : {v}" for k, v in renamed.items())
    return base + "\n\n--- DONNÉES OCR ---\n" + ocr_text


def process_context(cleaned_text: str, ocr_data: dict = None) -> dict:
    merged = merge_inputs(cleaned_text, ocr_data)
    prompt = PROMPT_TEMPLATE.format(merged_text=merged)

    try:
        response = client.responses.create(
            model=OPENAI_MODEL,
            input=prompt,
            temperature=0.0,
        )
    except Exception as e:
        print(f"[ERREUR OpenAI] {e}")
        return {}

    # OpenAI >1.0: la réponse est dans response.output
    raw = None
    if hasattr(response, "output_text"):
        raw = response.output_text
    else:
        # Tentative de parsing générique
        try:
            raw = response.output[0].content[0].text
        except Exception:
            raw = str(response)

    raw = re.sub(r"```json|```", "", raw).strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        match  = re.search(r"\{.*\}", raw, re.DOTALL)
        result = json.loads(match.group(0)) if match else {}

    return {
        "intent":      result.get("intent"),
        "vin":         result.get("vin"),
        "VIR":         result.get("VIR"),
        "license_plate": result.get("license_plate"),
        "modele":      result.get("modele"),
        "kilometrage": result.get("kilometrage"),
        "annee":       result.get("annee"),
        "type_panne":  result.get("type_panne"),
        "urgence":     result.get("urgence", "Faible"),
    }

# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":

    print(f"[DEBUG] Modèle : {OPENAI_MODEL}")
    print(f"[DEBUG] API base : {OPENAI_API_BASE}")
    print(f"[DEBUG] Clé    : {OPENAI_API_KEY[:8]}..." )
    print()

    # Vérification fichiers
    for p in [AGENT1_OUT, AGENT2_OUT]:
        if not p.exists():
            print(f"[ERREUR] Introuvable : {p}")
            exit(1)

    # Chargement
    print("[1/3] Chargement...")
    agent1 = json.loads(AGENT1_OUT.read_text(encoding="utf-8"))
    agent2 = json.loads(AGENT2_OUT.read_text(encoding="utf-8"))

    print("\n=== INPUT FUSIONNÉ ===")
    print(merge_inputs(agent1.get("cleaned_text", ""), agent2))

    # Appel LLM
    print("\n[2/3] Appel LLM...")
    result = process_context(agent1.get("cleaned_text", ""), agent2)

    if not result:
        print("[ERREUR] Aucun résultat généré.")
        exit(1)

    # Override with agent2 data if available
    result["vin"] = agent2.get("vin", result.get("vin"))
    result["license_plate"] = agent2.get("license_plate", result.get("license_plate"))
    result["modele"] = agent2.get("make_model", result.get("modele"))

    print("\n=== RÉSULTAT AGENT 3 ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Sauvegarde
    print("\n[3/3] Sauvegarde...")
    AGENT3_OUT.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    print(f"[OK] {AGENT3_OUT}")