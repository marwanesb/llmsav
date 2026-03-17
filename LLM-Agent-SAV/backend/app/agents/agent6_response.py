import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import httpx
import random

load_dotenv()

# Desactiver SSL (reseau avec proxy/certificat bloquant)
http_client = httpx.Client(verify=False)

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0,
    max_tokens=600,
    http_client=http_client,
)

# Template pour dossier COMPLET
prompt_cas_a = ChatPromptTemplate.from_template("""
Tu es un agent SAV professionnel Stellantis.
INSTRUCTION LANGUE (OBLIGATOIRE) :
Reponds EXACTEMENT dans cette langue : {langue}
Redige une reponse email professionnelle de prise en charge SAV.
Dossier :
- VIN            : {vin}
- Categorie      : {categorie}
- Panne          : {type_panne}
- Kilometrage    : {kilometrage} km
- Codes Diagnostic : {codes}
- Numero dossier : {num_dossier}
Procedures suggeres :
{procedures_techniques}
Informe le client que son dossier est complet et pris en charge.
Mentionne les codes diagnostic si presents.
Indique les prochaines etapes. Maximum 200 mots.
Termine toujours par : "Stellantis Customer Service"
""")

# Template pour ESCALADE
prompt_escalade = ChatPromptTemplate.from_template("""
Tu es un agent SAV professionnel Stellantis.
INSTRUCTION LANGUE (OBLIGATOIRE) :
Reponds EXACTEMENT dans cette langue : {langue}
Informe le client que son dossier a ete transmis a un conseiller 
humain qui le contactera prochainement.
Numero dossier : {num_dossier}
NE PAS demander des informations au client.
NE PAS expliquer ce qui manque.
Juste informer poliment de l'escalade. Maximum 100 mots.
Termine toujours par : "Stellantis Customer Service"
""")

def agent6_response(etat: dict) -> dict:
    """
    Agent 6: Generation de reponse finale SAV
    
    Recoit l'etat complet du dossier depuis les agents precedents:
    - Agent 1: Extraction email
    - Agent 2: Vision (images)
    - Agent 3: Contexte
    - Agent 4: Validation (VIN, coherence)
    - Agent 5: RAG (procedures techniques)
    
    Genere la reponse appropriee:
    - CAS A: Dossier complet → reponse de prise en charge
    - CAS B: Dossier incomplet → escalade humain
    
    Args:
        etat (dict): Etat du dossier avec les decisions des agents
        
    Returns:
        dict: Contient reponse_finale, num_dossier, cas, actions
    """
    
    # Extraire les informations
    manquants = etat.get("elements_manquants", [])
    vin_valide = etat.get("vin_valide", False)
    codes_diag = ", ".join(etat.get("codes_diagnostic", [])) or "Aucun"
    langue = etat.get("langue", "FR")
    vin_suffix = (etat.get("vin") or "0000")[-4:]
    
    # Generer le numero de dossier unique
    num_dossier = f"STL-2024-{vin_suffix or random.randint(1000, 9999)}"
    
    # LOGIQUE: Dossier complet ET VIN valide
    if not manquants and vin_valide:
        # CAS A: Dossier complet - prise en charge
        print(f"[Agent6] Traitement CAS A - Dossier complet pour VIN {vin_suffix}")
        
        try:
            chain = prompt_cas_a | llm
            reponse = chain.invoke({
                "langue": langue,
                "vin": etat.get("vin", "N/A"),
                "categorie": etat.get("categorie", "N/A"),
                "type_panne": etat.get("type_panne", "N/A"),
                "kilometrage": etat.get("kilometrage", "N/A"),
                "codes": codes_diag,
                "num_dossier": num_dossier,
                "procedures_techniques": etat.get("procedures_techniques", "Aucune procedure trouvee."),
            })
            cas = "A - Dossier complet"
            
        except Exception as e:
            print(f"[Agent6] ERREUR lors de la generation CAS A: {str(e)}")
            raise
    
    else:
        # CAS B: Dossier incomplet - escalade
        print(f"[Agent6] Traitement CAS B - Escalade pour VIN {vin_suffix}")
        print(f"[Agent6] Raison: manquants={len(manquants)}, vin_valide={vin_valide}")
        
        try:
            chain = prompt_escalade | llm
            reponse = chain.invoke({
                "langue": langue,
                "num_dossier": num_dossier,
            })
            cas = "B - Escalade humain"
            
        except Exception as e:
            print(f"[Agent6] ERREUR lors de la generation CAS B: {str(e)}")
            raise
    
    # Retourner le resultat
    resultat = {
        "reponse_finale": reponse.content if reponse else None,
        "num_dossier": num_dossier,
        "cas": cas,
    }
    
    print(f"[Agent6] Termine avec succes - Cas={cas}, Dossier={num_dossier}")
    
    return resultat
