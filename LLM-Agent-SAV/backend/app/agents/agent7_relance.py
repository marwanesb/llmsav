"""
Agent Relance / Follow-up — Agent 7
====================================
- Analyse les champs manquants (agent_4_validation)
- Détecte les champs illisibles sur l'image (agent_2 confidence < 0.5)
  → demande explicitement de renvoyer une photo plus nette
- Génère un email de relance personnalisé via Gemini
- Historise les tentatives
"""

import json
import time
import uuid
from datetime import datetime
from typing import Optional
from google import genai


def get_gemini_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


# ── Labels des champs manquants (Agent 4) ─────────────────────────────────────
FIELD_LABELS = {
    "FR": {
        "vin":               "Numéro VIN (17 caractères)",
        "kilometrage":       "Kilométrage actuel du véhicule",
        "annee":             "Année de mise en circulation",
        "modele":            "Modèle du véhicule",
        "description_panne": "Description détaillée de la panne (type de panne)",
        "plaque":            "Numéro de plaque d'immatriculation",
        "plate":             "Numéro de plaque d'immatriculation",
        "vir":               "Vehicle Inspection Report (VIR)",
        "code_diir":         "Code DIIR",
    },
    "EN": {
        "vin":               "VIN number (17 characters)",
        "kilometrage":       "Current vehicle mileage",
        "annee":             "Year of first registration",
        "modele":            "Vehicle model",
        "description_panne": "Fault description (type of fault)",
        "plaque":            "License plate number",
        "plate":             "License plate number",
        "vir":               "Vehicle Inspection Report (VIR)",
        "code_diir":         "DIIR code",
    },
    "AR": {
        "vin":               "رقم VIN (17 حرفاً)",
        "kilometrage":       "عداد المسافات الحالي للمركبة",
        "annee":             "سنة التسجيل الأول",
        "modele":            "طراز المركبة",
        "description_panne": "وصف العطل (نوع المشكلة)",
        "plaque":            "رقم لوحة التسجيل",
        "plate":             "رقم لوحة التسجيل",
        "vir":               "تقرير فحص المركبة (VIR)",
        "code_diir":         "رمز DIIR",
    },
}

# ── Labels des champs illisibles (Agent 2 — image) ────────────────────────────
IMAGE_FIELD_LABELS = {
    "FR": {
        "vin":         "le numéro VIN",
        "plate":       "la plaque d'immatriculation",
        "plaque":      "la plaque d'immatriculation",
        "kilometrage": "le kilométrage",
        "model_hint":  "la référence du modèle",
    },
    "EN": {
        "vin":         "VIN number",
        "plate":       "license plate",
        "plaque":      "license plate",
        "kilometrage": "mileage",
        "model_hint":  "model reference",
    },
    "AR": {
        "vin":         "رقم VIN",
        "plate":       "لوحة التسجيل",
        "plaque":      "لوحة التسجيل",
        "kilometrage": "عداد المسافات",
        "model_hint":  "مرجع الطراز",
    },
}

# ── System prompts Gemini ──────────────────────────────────────────────────────
SYSTEM_PROMPTS = {
    "FR": """Tu es un agent SAV professionnel de Stellantis.
Ta mission : rédiger un email de relance courtois, personnalisé et professionnel.

Règles STRICTES :
- Ton poli, professionnel, empathique
- Si des champs sont illisibles sur l'image : explique clairement que la photo
  reçue n'est pas assez nette et demande explicitement de renvoyer une nouvelle
  photo du même document (meilleure luminosité, sans flou, cadrage droit)
- Cite les champs illisibles avec leur nom compréhensible par le client
- Cite aussi les champs manquants s'il y en a
- Mentionne le numéro de dossier
- Mentionne les informations déjà correctement lues pour rassurer
- Termine UNIQUEMENT par "Cordialement," suivi de "Service SAV Stellantis"
- NE JAMAIS terminer par des ?, !, *, #, ou tout autre caractère spécial
- Longueur : 150-250 mots
""",
    "EN": """You are a professional Stellantis after-sales service agent.
Your mission: write a courteous, personalized and professional follow-up email.

STRICT rules:
- Polite, professional, empathetic tone
- If image fields are unreadable: clearly explain the photo was not clear enough
  and explicitly ask to resend a clearer photo (better lighting, no blur, straight framing)
- List unreadable fields with customer-friendly names
- Also list missing fields if any
- Mention the case number
- Mention correctly read info to reassure the customer
- End ONLY with "Sincerely," followed by "Stellantis After-Sales Service"
- NEVER end with ?, !, *, # or any special characters
- Length: 150-250 words
""",
    "AR": """أنت وكيل خدمة ما بعد البيع المحترف في ستيلانتيس.
مهمتك: كتابة بريد إلكتروني متابعة مهذب ومخصص واحترافي.

قواعد صارمة:
- نبرة مهذبة ومهنية ومتعاطفة
- إذا كانت حقول الصورة غير مقروءة: اشرح بوضوح أن الصورة المستلمة غير واضحة
  واطلب صراحةً إرسال صورة أوضح للوثيقة نفسها
- اذكر الحقول غير المقروءة بأسماء مفهومة للعميل
- اذكر أيضاً الحقول الناقصة إن وجدت
- اذكر رقم الملف
- أشر إلى المعلومات المقروءة بشكل صحيح لطمأنة العميل
- اختم فقط بـ"مع التحية" متبوعة بـ"خدمة ما بعد البيع ستيلانتيس"
- لا تنهِ الرسالة أبداً بـ ? ! * # أو أي رموز خاصة
- الطول: 150-250 كلمة
""",
}

# ── Historique ─────────────────────────────────────────────────────────────────
_history: list[dict] = []


def get_history() -> list[dict]:
    return _history


def _save_to_history(entry: dict) -> None:
    _history.append(entry)
    if len(_history) > 100:
        _history.pop(0)


# ── Agent principal ────────────────────────────────────────────────────────────
def run_agent_followup(
    api_key: str,
    agent_1_output: dict,
    agent_2_output: dict,
    agent_4_output: dict,
    agent_6_output: Optional[dict] = None,
    num_tentative: int = 1,
) -> dict:
    start_time = time.time()

    # ── 1. Langue ─────────────────────────────────────────────────────────────
    langue = agent_1_output.get("langue_detectee", "FR").upper()
    if langue not in ("FR", "EN", "AR"):
        langue = "FR"

    # ── 2. Champs manquants (Agent 4) ─────────────────────────────────────────
    missing_fields_raw: list = agent_4_output.get("missing_fields", [])
    validation_details: dict = agent_4_output.get("validation_details", {})

    for field, status in validation_details.items():
        if status == "MISSING" and field not in missing_fields_raw:
            missing_fields_raw.append(field)

    field_labels = FIELD_LABELS.get(langue, FIELD_LABELS["FR"])
    missing_labeled = [
        field_labels.get(f, f.replace("_", " ").title())
        for f in missing_fields_raw
    ]

    # ── 3. Confiance image (Agent 2) — champs illisibles ──────────────────────
    extracted  = agent_2_output.get("extracted_candidates", {})
    confidence = agent_2_output.get("confidence_scores", {})
    image_desc = agent_2_output.get("image_description", "le document joint")

    LOW_CONF = 0.5  # seuil de confiance minimum

    # Champs illisibles = confidence < 0.5
    champs_illisibles: dict = {
        k: round(float(v), 2)
        for k, v in confidence.items()
        if isinstance(v, (int, float)) and v < LOW_CONF
    }

    # Champs bien lus = confidence >= 0.7 ET validation VALID → contexte connu
    contexte_connu: dict = {}
    for key, val in extracted.items():
        if val and validation_details.get(key) == "VALID":
            score = confidence.get(key, 0)
            if isinstance(score, (int, float)) and score >= 0.7:
                contexte_connu[key] = val

    # Numéro de dossier
    num_dossier = "STL-2024-0000"
    if agent_6_output:
        num_dossier = agent_6_output.get("num_dossier", num_dossier)

    # ── 4. Construire les sections du prompt ──────────────────────────────────

    # Section champs illisibles (uniquement si confidence faible)
    img_labels = IMAGE_FIELD_LABELS.get(langue, IMAGE_FIELD_LABELS["FR"])

    if champs_illisibles:
        illisibles_list = "\n".join(
            f"  - {img_labels.get(k, k)} (confiance OCR : {v*100:.0f}%)"
            for k, v in champs_illisibles.items()
        )
        image_section_fr = (
            f"PROBLÈME IMAGE — CHAMPS ILLISIBLES :\n"
            f"L'image reçue \"{image_desc}\" est trop floue ou mal cadrée.\n"
            f"Les champs suivants n'ont pas pu être lus avec certitude :\n"
            f"{illisibles_list}\n"
            f"→ Demander EXPLICITEMENT et CLAIREMENT au client de renvoyer\n"
            f"  une nouvelle photo du MÊME document avec :\n"
            f"  * Meilleure luminosité (éviter le contre-jour)\n"
            f"  * Document à plat, cadrage droit\n"
            f"  * Sans flou de bougé\n"
            f"  Expliquer que c'est indispensable pour traiter son dossier."
        )
        image_section_en = (
            f"IMAGE ISSUE — UNREADABLE FIELDS:\n"
            f"The received image \"{image_desc}\" is too blurry or poorly framed.\n"
            f"The following fields could not be read with certainty:\n"
            f"{illisibles_list}\n"
            f"→ EXPLICITLY ask the customer to resend a NEW clearer photo of the\n"
            f"  SAME document: better lighting, flat/straight, no motion blur."
        )
        image_section_ar = (
            f"مشكلة في الصورة — حقول غير مقروءة:\n"
            f"الصورة المستلمة \"{image_desc}\" ضبابية أو ملتقطة بشكل غير صحيح.\n"
            f"الحقول التالية لم تُقرأ بدقة:\n"
            f"{illisibles_list}\n"
            f"→ اطلب صراحةً من العميل إعادة إرسال صورة أوضح لنفس الوثيقة."
        )
        image_sections = {"FR": image_section_fr, "EN": image_section_en, "AR": image_section_ar}
        image_block = image_sections.get(langue, image_section_fr)
    else:
        image_block = ""

    # Section champs manquants
    missing_str = "\n".join(f"  - {lbl}" for lbl in missing_labeled) \
                  or "  (aucun champ manquant par ailleurs)"

    # Section contexte connu
    known_str = "\n".join(f"  - {k.upper()}: {v}" for k, v in contexte_connu.items()) \
                or "  (aucune information confirmée pour l'instant)"

    # Note urgence (tentative 2+)
    urgency = ""
    if num_tentative >= 2:
        urgency_map = {
            "FR": f"\n⚠️ {num_tentative}ème tentative. Ton légèrement plus urgent, rester professionnel.",
            "EN": f"\n⚠️ Attempt {num_tentative}. Slightly more urgent tone, stay professional.",
            "AR": f"\n⚠️ المحاولة {num_tentative}. نبرة أكثر إلحاحاً مع الحفاظ على الاحترافية.",
        }
        urgency = urgency_map.get(langue, "")

    # ── 5. Prompt final ───────────────────────────────────────────────────────
    # Directive image explicite pour éviter hallucinations Gemini
    if image_block:
        image_directive = (
            "=== PROBLÈME IMAGE CONFIRMÉ PAR OCR ===\n"
            + image_block +
            "\n======================================="
        )
    else:
        image_directive = (
            "=== IMAGE : AUCUN PROBLÈME OCR ===\n"
            "Tous les scores de confiance sont >= 0.5 — image correctement lue.\n"
            "INTERDICTION ABSOLUE de mentionner un problème d'image.\n"
            "INTERDICTION ABSOLUE de demander de renvoyer une photo.\n"
            "INTERDICTION ABSOLUE d'inventer des champs illisibles.\n"
            "Les champs manquants sont des informations absentes du dossier,\n"
            "PAS des problèmes de lecture d'image.\n"
            "==================================="
        )

    user_prompt = f"""Numéro de dossier : {num_dossier}
Langue : {langue}
Tentative n° : {num_tentative}
{urgency}

{image_directive}

INFORMATIONS DÉJÀ CORRECTEMENT LUES (citer pour rassurer le client) :
{known_str}

INFORMATIONS MANQUANTES À DEMANDER AU CLIENT :
{missing_str}

RÈGLES ABSOLUES :
- Respecter strictement la directive IMAGE ci-dessus
- Terminer UNIQUEMENT par "Cordialement," puis "Service SAV Stellantis"
- Aucun caractère spécial (?, !, *, #) après la signature
- Ne jamais inventer d'informations non fournies

Retourner UNIQUEMENT ce JSON brut (pas de markdown, pas de balises) :
{{
  "objet": "...",
  "corps": "...",
  "resume_relance": "..."
}}"""

    # ── 6. Appel Gemini (ou Fallback Local) ───────────────────────────────────
    if not api_key:
        print("[Agent7] No API Key provided. Using local fallback.")
        return local_relance_fallback(langue, num_dossier, missing_fields_raw, missing_labeled, contexte_connu, agent_4_output)

    try:
        client  = get_gemini_client(api_key)
        sys_pmt = SYSTEM_PROMPTS.get(langue, SYSTEM_PROMPTS["FR"])

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{sys_pmt}\n\n{user_prompt}",
        )
        raw_text = response.text.strip()
        email_data = _parse_gemini_response(raw_text)
        model_used = "gemini-2.5-flash"
    except Exception as e:
        print(f"[Agent7] Gemini call failed: {e}. Falling back to local.")
        return local_relance_fallback(langue, num_dossier, missing_fields_raw, missing_labeled, contexte_connu, agent_4_output)

    # Nettoyage final : supprimer caractères parasites en fin de corps
    corps = email_data.get("corps", raw_text).rstrip("?!*#~`")

    # ── 8. Construire le résultat ─────────────────────────────────────────────
    relance_id = f"REL-{uuid.uuid4().hex[:8].upper()}"
    elapsed    = round(time.time() - start_time, 2)
    timestamp  = datetime.now().isoformat()

    result = {
        "relance_id":               relance_id,
        "num_dossier":              num_dossier,
        "timestamp":                timestamp,
        "num_tentative":            num_tentative,
        "langue":                   langue,
        "champs_manquants":         missing_fields_raw,
        "champs_manquants_libelles": missing_labeled,
        "champs_illisibles_image":  champs_illisibles,
        "demande_renvoi_image":     len(champs_illisibles) > 0,
        "contexte_connu":           contexte_connu,
        "email_relance": {
            "objet": email_data.get("objet", "Demande d'informations complémentaires"),
            "corps": corps,
        },
        "resume_relance":   email_data.get("resume_relance", ""),
        "is_valid":         agent_4_output.get("is_valid", False),
        "coherence_alerts": agent_4_output.get("coherence_alerts", []),
        "processing_time_s": elapsed,
        "model_used":        model_used,
    }

    _save_to_history({
        "relance_id":         relance_id,
        "num_dossier":        num_dossier,
        "timestamp":          timestamp,
        "num_tentative":      num_tentative,
        "langue":             langue,
        "manquants":          missing_fields_raw,
        "illisibles":         list(champs_illisibles.keys()),
        "renvoi_image":       len(champs_illisibles) > 0,
        "objet":              result["email_relance"]["objet"],
    })

    return result


def local_relance_fallback(lang, dossier, m_raw, m_labels, known, agent4_out):
    """Générateur de relance local (sans LLM) en cas d'absence de clé ou d'erreur."""
    
    templates = {
        "FR": {
            "objet": f"Complément d'information nécessaire - Dossier {dossier}",
            "intro": "Bonjour,\n\nNous avons bien reçu votre demande concernant votre véhicule Stellantis.",
            "corps": "Cependant, il nous manque des éléments indispensables pour traiter votre dossier :\n\n{fields}\n\nPourriez-vous nous communiquer ces informations ? Cela nous permettra de finaliser l'analyse technique de votre demande.",
            "outro": "Cordialement,\nService SAV Stellantis"
        },
        "EN": {
            "objet": f"Additional Information Required - Case {dossier}",
            "intro": "Hello,\n\nWe have received your request regarding your Stellantis vehicle.",
            "corps": "However, we are missing some essential information to process your case:\n\n{fields}\n\nPlease provide these details as soon as possible so we can finalize the technical analysis.",
            "outro": "Sincerely,\nStellantis After-Sales Service"
        }
    }
    
    t = templates.get(lang.upper(), templates["FR"])
    fields_str = "\n".join([f"  • {lbl}" for lbl in m_labels])
    
    email_body = f"{t['intro']}\n\n{t['corps'].format(fields=fields_str)}\n\n{t['outro']}"
    
    res = {
        "relance_id": f"REL-LOCAL-{uuid.uuid4().hex[:6].upper()}",
        "num_dossier": dossier,
        "timestamp": datetime.now().isoformat(),
        "num_tentative": 1,
        "langue": lang,
        "champs_manquants": m_raw,
        "champs_manquants_libelles": m_labels,
        "champs_illisibles_image": {},
        "demande_renvoi_image": False,
        "contexte_connu": known,
        "email_relance": {
            "objet": t["objet"],
            "corps": email_body
        },
        "resume_relance": f"Relance locale (Auto) - {len(m_raw)} champs manquants",
        "is_valid": agent4_out.get("is_valid", False),
        "coherence_alerts": agent4_out.get("coherence_alerts", []),
        "processing_time_s": 0.01,
        "model_used": "local_fallback"
    }
    return res


def _parse_gemini_response(raw: str) -> dict:
    cleaned = raw
    if "```json" in cleaned:
        cleaned = cleaned.split("```json")[1].split("```")[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```")[1].split("```")[0].strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "objet":          "Demande d'informations complémentaires – Dossier SAV",
            "corps":          raw,
            "resume_relance": "Email généré (parsing JSON échoué)",
        }