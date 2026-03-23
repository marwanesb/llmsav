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
from langchain_openai import ChatOpenAI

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

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://openrouter.ai/api/v1").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "google/gemini-2.0-flash-exp:free").strip()

if not OPENAI_API_KEY:
    raise SystemExit(
        "[ERREUR] Clé API OpenRouter manquante. Définissez OPENAI_API_KEY dans le fichier .env."
    )

# client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)
client = ChatOpenAI(
    model=OPENAI_MODEL,
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_API_BASE,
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

REMARQUE IMPORTANTE :
- Si le texte contient des informations de facturation (facture, montant, date, numéro, émetteur, etc.), remplis aussi les champs relatifs à la facture.
- Ne laisse aucun champ manquant si l'information est présente ; mets "null" uniquement si l'information est vraiment absente.

{{
  "intent":          "<Réclamation garantie | Défaut moteur | Suivi SAV | Demande information | Autre>",
  "vin":             "<VIN 17 caractères ou null>",
  "VIR":             "<Vehicle Inspection Report Format constructeur ou null>",
  "license_plate":   "<Plaque d'immatriculation ou null>",
  "modele":          "<Marque + modèle ou null>",
  "kilometrage":     "<kilométrage avec unité ex: 35 000 km, ou null>",
  "annee":           "<Année du véhicule ou null>",
  "type_panne":      "<description courte de la panne ou null>",
  "urgence":         "<Haute | Moyenne | Faible>",

  "issuer":          "<Émetteur de la facture ou null>",
  "invoice_date":    "<Date de la facture ou null>",
  "invoice_number":  "<Numéro de facture ou null>",
  "customer_name":   "<Nom du destinataire ou null>",
  "payment_method":  "<Mode de paiement ou null>",
  "payment_terms":   "<Conditions de paiement ou null>",
  "amount_ht":       "<Montant hors taxes ou null>",
  "amount_ttc":      "<Montant TTC ou null>",
  "line_items":      "<Principales lignes de coût ou null>"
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
    ocr_text = "\n".join(f"{k} : {v}" for k, v in ocr_data.items())
    return base + "\n\n--- DONNÉES OCR ---\n" + ocr_text


def extract_invoice_from_description(text: str) -> dict:
    """Try to parse invoice-related fields from `image_description` text."""
    out = {
        "issuer": None,
        "invoice_date": None,
        "invoice_number": None,
        "customer_name": None,
        "payment_method": None,
        "payment_terms": None,
        "amount_ht": None,
        "amount_ttc": None,
        "line_items": None,
    }

    # issuer
    m = re.search(r"facture émise par \"([^\"]+)\"", text, re.IGNORECASE)
    if m:
        out["issuer"] = m.group(1).strip()

    # invoice date
    m = re.search(r"dat[ée]e (?:du|le) (\d{2}/\d{2}/\d{4})", text, re.IGNORECASE)
    if not m:
        m = re.search(r"(\d{2}/\d{2}/\d{4})", text)
    if m:
        out["invoice_date"] = m.group(1)

    # invoice number
    m = re.search(r"num[ée]ro de facture\s*([A-Za-z0-9\-]+)", text, re.IGNORECASE)
    if m:
        out["invoice_number"] = m.group(1).strip()

    # customer name
    m = re.search(r"adress[ée]e (?:à|a)\s*(M\.?\s*[A-Za-z\-\s]+?)\s+pour", text, re.IGNORECASE)
    if m:
        out["customer_name"] = m.group(1).strip()

    # payment method
    m = re.search(r"mode de r[ée]glement est \"([^\"]+)\"", text, re.IGNORECASE)
    if m:
        out["payment_method"] = m.group(1).strip()

    # amounts
    m = re.search(r"montant total hors taxes est de\s*([0-9\s,\.]+\s*€)", text, re.IGNORECASE)
    if m:
        out["amount_ht"] = m.group(1).strip()
    m = re.search(r"montant total TTC (?:à payer )?est de\s*([0-9\s,\.]+\s*€)", text, re.IGNORECASE)
    if m:
        out["amount_ttc"] = m.group(1).strip()

    # line items (simple extraction)
    m = re.search(r"incluant\s+(.+?)\.\s+Le montant", text, re.IGNORECASE | re.DOTALL)
    if m:
        out["line_items"] = m.group(1).strip()

    return out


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

    # If the LLM didn't extract invoice/facture info, try to parse from the OCR description
    invoice_info = {}
    if ocr_data and isinstance(ocr_data, dict):
        img_desc = ocr_data.get("image_description")
        if isinstance(img_desc, str) and img_desc.strip():
            invoice_info = extract_invoice_from_description(img_desc)

    return {
        "intent":          result.get("intent"),
        "vin":             result.get("vin"),
        "VIR":             result.get("VIR"),
        "license_plate":   result.get("license_plate"),
        "modele":          result.get("modele"),
        "kilometrage":     result.get("kilometrage"),
        "annee":           result.get("annee"),
        "type_panne":      result.get("type_panne"),
        "urgence":         result.get("urgence", "Faible"),

        # From image_description / facture
        "issuer":          result.get("issuer") or invoice_info.get("issuer"),
        "invoice_date":    result.get("invoice_date") or invoice_info.get("invoice_date"),
        "invoice_number":  result.get("invoice_number") or invoice_info.get("invoice_number"),
        "customer_name":   result.get("customer_name") or invoice_info.get("customer_name"),
        "payment_method":  result.get("payment_method") or invoice_info.get("payment_method"),
        "payment_terms":   result.get("payment_terms") or invoice_info.get("payment_terms"),
        "amount_ht":       result.get("amount_ht") or invoice_info.get("amount_ht"),
        "amount_ttc":      result.get("amount_ttc") or invoice_info.get("amount_ttc"),
        "line_items":      result.get("line_items") or invoice_info.get("line_items"),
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