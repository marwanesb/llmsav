"""
AGENT 3 — Context & Intent Understanding
Output : agent3_output.json
"""

import json
import os
import re
import pathlib
import logging

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────

# Logger configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Charge les variables d'environnement depuis le fichier .env du backend
# On remonte vers backend/.env
BASE_DIR = pathlib.Path(__file__).parent
ENV_PATH = BASE_DIR.parent.parent / ".env"
load_dotenv(ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

if not GEMINI_API_KEY:
    # Attempt to find it relative to the script if the first attempt failed
    load_dotenv(pathlib.Path(__file__).resolve().parent.parent.parent / ".env")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not GEMINI_API_KEY:
    raise SystemExit(
        "[ERREUR] Clé API Gemini manquante. Définissez GEMINI_API_KEY dans le fichier .env."
    )

# client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)
client = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    google_api_key=GEMINI_API_KEY,
    temperature=0.0
)

# ─────────────────────────────────────────────────────────────────────────────
# Chemins
# ─────────────────────────────────────────────────────────────────────────────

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
        # Use LangChain invoke instead of OpenAI create
        response = client.invoke(prompt)
        raw = response.content
    except Exception as e:
        print(f"[ERREUR Gemini] {e}")
        return {}

    # Cleaning response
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

    print(f"[DEBUG] Modèle : {GEMINI_MODEL}")
    print(f"[DEBUG] Clé    : {GEMINI_API_KEY[:8]}..." )
    print()

    # Vérification fichiers
    for p in [AGENT1_OUT, AGENT2_OUT]:
        if not p.exists():
            print(f"[ERREUR] Introuvable : {p}")
            # Creation of dummy files for testing if they don't exist
            if p == AGENT1_OUT:
                p.write_text(json.dumps({"cleaned_text": "Sample text for testing engine failure"}), encoding="utf-8")
            else:
                p.write_text(json.dumps({"vin": "1234567890ABCDEFG"}), encoding="utf-8")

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

    print("\n=== RÉSULTAT AGENT 3 ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Sauvegarde
    print("\n[3/3] Sauvegarde...")
    AGENT3_OUT.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    print(f"[OK] {AGENT3_OUT}")
�────────────────────────────────────────────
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