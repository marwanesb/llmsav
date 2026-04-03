import logging
from typing import Dict, Any

from app.agents.agent1_intake import run_intake
from app.agents.agent3_context import process_context
from typing import TypedDict, Optional, List, Dict, Any
from langgraph.graph import StateGraph, START, END

# --- Teammate Imports ---
from app.agents.agent2_vision import run_agent2 as teammate_run_agent2
from app.agents.agent3_context import process_context
from app.agents.agent4_validation import run_agent4 as my_run_agent4
from app.agents.agent5_matching import get_agent5_matching
from app.agents.agent6_response import agent6_response
from app.schemas.domain import ExtractedCaseContext

logger = logging.getLogger(__name__)

class WorkflowOrchestrator:
    """
    The Orchestrator Agent manages the sequence and data flow between all sub-agents.
    It acts as the single source of truth for the 'state' (etat) of a ticket.
    """
    def __init__(self):
        # Load Agent 5 Matching pipeline singleton
        self.agent5 = get_agent5_matching()

    def process_ticket(self, raw_message: str) -> Dict[str, Any]:
        logger.info("🚀 [Orchestrator] Starting Workflow Pipeline...")
        
        # --- 0. Initialize State ---
        # We build this 'etat' dictionary to pass between agents exactly as Agent 6 expects
        etat = {
            "raw_text": raw_message,
            "codes_diagnostic": [],
            "elements_manquants": [],
        }

        try:
            # --- 1. AGENT 1: INTAKE & RECEPTION ---
            logger.info("[Orchestrator] 📥 Calling Agent 1 (Intake & Reception)")
            agent1_res = run_intake(raw_message)
            
            etat["langue"] = agent1_res.language
            etat["vin"] = agent1_res.vin
            etat["kilometrage"] = agent1_res.mileage
            etat["has_images"] = agent1_res.images
            etat["cleaned_text"] = agent1_res.text

            # --- 2. AGENT 2: VISION ---
            etat["ocr_data"] = {}
            if etat["has_images"]:
                logger.info("[Orchestrator] 🔍 Images detected! (Bypassed for pure text workflow)")
                # future implementation: etat["ocr_data"] = run_agent2(image_path)

            # --- 3. AGENT 3: CONTEXT & INTENT ---
            logger.info("[Orchestrator] 🧠 Calling Agent 3 (Context & Intent)")
            context_res = process_context(etat["cleaned_text"], etat["ocr_data"])
            
            etat["categorie"] = context_res.get("intent", "Autre")
            etat["type_panne"] = context_res.get("type_panne", etat["cleaned_text"][:50])
            etat["urgence"] = context_res.get("urgence", "Moyenne")
            
            if context_res.get("vin"): etat["vin"] = context_res["vin"]
            if context_res.get("kilometrage"): etat["kilometrage"] = context_res["kilometrage"]
            etat["modele"] = context_res.get("modele", "")

            # --- 4. AGENT 4: VALIDATION ---
            logger.info("[Orchestrator] ✅ Calling Agent 4 (Validation)")
            # Simulated Agent 4 rule engine:
            etat["vin_valide"] = bool(etat.get("vin") and len(str(etat["vin"])) >= 10)
            if not etat.get("vin"): etat["elements_manquants"].append("VIN")
            if not etat.get("modele"): etat["elements_manquants"].append("Modèle du véhicule")

            # --- 5. AGENT 5: RETRIEVAL & MATCHING ---
            logger.info("[Orchestrator] 🗂️ Calling Agent 5 (Semantic Case Matching)")
            agent5_ctx = ExtractedCaseContext(
                detected_language=etat["langue"],
                issue_summary=etat["type_panne"],
                urgency=etat["urgence"].lower() if etat["urgence"] else "medium",
                key_entities={"vin": etat.get("vin"), "model": etat.get("modele"), "mileage": etat.get("kilometrage")}
            )
            match_result = self.agent5.match(agent5_ctx, etat["cleaned_text"])
            
            if match_result.top_matches:
                procedures = "\n".join([f"- {m.content}" for m in match_result.top_matches])
            else:
                procedures = "Aucune procédure historique trouvée."
            
            etat["procedures_techniques"] = procedures
            etat["match_score"] = match_result.confidence_score

            # --- 6. AGENT 6: RESPONSE GENERATION ---
            logger.info("[Orchestrator] 💬 Calling Agent 6 (Response Generator)")
            final_response = agent6_response(etat)
            etat["agent6_result"] = final_response

            logger.info(f"🎉 [Orchestrator] Workflow Finished! Decision: {final_response.get('cas')}")
            return etat
        
        except Exception as e:
            logger.error(f"❌ [Orchestrator] Pipeline Error: {str(e)}", exc_info=True)
            etat["error"] = str(e)
            return etat

# 1. Define the Global State
class SAVState(TypedDict):
    email_brut: str
    image_detectee: bool          
    image_path: Optional[str]     
    texte_nettoye: str            
    donnees_ocr: Optional[dict]       
    categorie: str                
    entites: Dict[str, Any]       
    validation_status: bool       
    elements_manquants: List[str] 
    template_match: Optional[str] 
    reponse_finale: str           

# 2. Agent Wrapper Functions

def run_agent1(state: SAVState):
    print("--- Running Agent 1: Intake (Placeholder) ---")
    # Waiting on teammate's code for Agent 1. 
    # For now, it just passes the state through.
    return state 

def run_agent2(state: SAVState):
    print("--- Running Agent 2: Vision OCR ---")
    image_path = state.get("image_path") 
    
    if image_path:
        vision_result = teammate_run_agent2(image_path)
        if vision_result:
            return {"donnees_ocr": vision_result.model_dump()}
            
    return {"donnees_ocr": None}

def run_agent3(state: SAVState):
    print("--- Running Agent 3: Context & Intent ---")
    texte = state.get("texte_nettoye", "")
    ocr = state.get("donnees_ocr") 
    
    result = process_context(cleaned_text=texte, ocr_data=ocr)
    
    return {
        "categorie": result.get("intent", "Autre"),
        "entites": {
            "vin": result.get("vin"),
            "vir": result.get("VIR"),
            "license_plate": result.get("license_plate"),
            "modele": result.get("modele"),
            "kilometrage": result.get("kilometrage"),
            "annee": result.get("annee"),
            "type_panne": result.get("type_panne"),
            "urgence": result.get("urgence", "Faible")
        }
    }

def run_agent4(state: SAVState):
    print("--- Running Agent 4: Validation Engine ---")
    
    # Map French 'entites' to English 'entities' for your standalone script
    agent4_input = {"entities": state.get("entites", {})}
    result = my_run_agent4(agent4_input)
    
    # Map English outputs back to French state keys
    return {
        "validation_status": result.get("validation_status", False),
        "elements_manquants": result.get("missing_elements", [])
    }

def run_agent5(state: SAVState):
    print("--- Running Agent 5: Knowledge Matching ---")
    entites = state.get("entites", {})
    
    context_for_agent5 = ExtractedCaseContext(
        detected_language="FR", 
        issue_summary=entites.get("type_panne", ""),
        urgency=entites.get("urgence", "Moyenne"),
        key_entities={
            "vin": entites.get("vin"),
            "model": entites.get("modele"),
            "mileage": entites.get("kilometrage"),
            "year": entites.get("annee")
        }
    )
    
    matcher = get_agent5_matching()
    customer_message = state.get("email_brut", "")
    match_result = matcher.match(context_for_agent5, customer_message)
    
    return {"template_match": match_result.reasoning}

def run_agent6(state: SAVState):
    print("--- Running Agent 6: Response Generation ---")
    
    agent6_input = {
        "elements_manquants": state.get("elements_manquants", []),
        "vin_valide": state.get("validation_status", False),
        "vin": state.get("entites", {}).get("vin", ""),
        "categorie": state.get("categorie", "N/A"),
        "type_panne": state.get("entites", {}).get("type_panne", "N/A"),
        "kilometrage": state.get("entites", {}).get("kilometrage", "N/A"),
        "langue": "FR"
    }
    
    result = agent6_response(agent6_input)
    return {"reponse_finale": result.get("reponse_finale")}

def run_agent7(state: SAVState):
    print("--- Running Agent 7: Relance (Placeholder) ---")
    # Waiting on teammate's Agent 7 code
    return state

# 3. Define Conditional Routing Logic
def route_after_intake(state: SAVState) -> str:
    if state.get("image_detectee"):
        return "agent2_vision"
    return "agent3_context"

def route_after_validation(state: SAVState) -> str:
    if state.get("validation_status"):
        return "agent5_matching"
    return "agent7_relance"

# 4. Build the Graph
def build_orchestrator():
    workflow = StateGraph(SAVState)

    workflow.add_node("agent1_intake", run_agent1)
    workflow.add_node("agent2_vision", run_agent2)
    workflow.add_node("agent3_context", run_agent3)
    workflow.add_node("agent4_validation", run_agent4)
    workflow.add_node("agent5_matching", run_agent5)
    workflow.add_node("agent6_response", run_agent6)
    workflow.add_node("agent7_relance", run_agent7)

    workflow.add_edge(START, "agent1_intake")
    
    workflow.add_conditional_edges(
        "agent1_intake",
        route_after_intake,
        {
            "agent2_vision": "agent2_vision",
            "agent3_context": "agent3_context"
        }
    )
    
    workflow.add_edge("agent2_vision", "agent3_context")
    workflow.add_edge("agent3_context", "agent4_validation")

    workflow.add_conditional_edges(
        "agent4_validation",
        route_after_validation,
        {
            "agent5_matching": "agent5_matching",
            "agent7_relance": "agent7_relance"
        }
    )

    workflow.add_edge("agent5_matching", "agent6_response")
    workflow.add_edge("agent6_response", END)
    workflow.add_edge("agent7_relance", END)

    app = workflow.compile()
    return app
