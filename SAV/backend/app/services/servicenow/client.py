import httpx
import os
from typing import Dict, Any, Optional

class ServiceNowClient:
    """
    Client HTTP pour interagir avec l'API ServiceNow.
    Gère l'authentification et les requêtes de base (GET, POST, PATCH).
    """

    def __init__(self):
        """Initialise le client avec les credentials de l'environnement."""
        self.instance_url = os.getenv("SERVICENOW_INSTANCE_URL", "").rstrip("/")
        self.username = os.getenv("SERVICENOW_USERNAME", "")
        self.password = os.getenv("SERVICENOW_PASSWORD", "")
        
        if not self.instance_url:
            raise ValueError("SERVICENOW_INSTANCE_URL n'est pas défini dans l'environnement.")

        self.auth = (self.username, self.password)
        self.headers = {"Accept": "application/json", "Content-Type": "application/json"}
        # Timeout générique pour les appels API
        self.timeout = 10.0

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Effectue une requête GET sur l'API ServiceNow.
        
        Args:
            endpoint: Le chemin de l'endpoint (ex: 'incident').
            params: Paramètres de requête optionnels.
            
        Returns:
            La réponse JSON sous forme de dictionnaire.
        """
        url = f"{self.instance_url}/api/now/table/{endpoint}"
        with httpx.Client(auth=self.auth, headers=self.headers, timeout=self.timeout) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()

    def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Effectue une requête POST sur l'API ServiceNow.
        
        Args:
            endpoint: Le chemin de l'endpoint.
            data: Les données JSON à envoyer.
            
        Returns:
            La réponse JSON sous forme de dictionnaire.
        """
        url = f"{self.instance_url}/api/now/table/{endpoint}"
        with httpx.Client(auth=self.auth, headers=self.headers, timeout=self.timeout) as client:
            response = client.post(url, json=data)
            response.raise_for_status()
            return response.json()

    def patch(self, endpoint: str, sys_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Effectue une requête PATCH sur l'API ServiceNow pour mettre à jour une ressource.
        
        Args:
            endpoint: Le chemin de l'endpoint.
            sys_id: L'identifiant unique de la ressource.
            data: Les données JSON à mettre à jour.
            
        Returns:
            La réponse JSON sous forme de dictionnaire.
        """
        url = f"{self.instance_url}/api/now/table/{endpoint}/{sys_id}"
        with httpx.Client(auth=self.auth, headers=self.headers, timeout=self.timeout) as client:
            response = client.patch(url, json=data)
            response.raise_for_status()
            return response.json()
