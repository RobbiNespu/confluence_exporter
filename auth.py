"""
Authentication module for Confluence API
"""
import requests
import base64
from typing import Dict
from config import Config

class ConfluenceAuth:
    """Handle Confluence authentication"""
    
    def __init__(self):
        self.base_url = Config.CONFLUENCE_BASE_URL
        self.username = Config.CONFLUENCE_USERNAME
        self.password = Config.CONFLUENCE_PASSWORD
        self.api_token = Config.CONFLUENCE_API_TOKEN
        
    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for Confluence API"""
        if self.api_token:
            return {
                'Authorization': f'Bearer {self.api_token}',
                'Content-Type': 'application/json'
            }
        elif self.username and self.password:
            credentials = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
            return {
                'Authorization': f'Basic {credentials}',
                'Content-Type': 'application/json'
            }
        else:
            raise ValueError("No valid Confluence authentication credentials provided")
    
    def test_connection(self) -> bool:
        """Test the Confluence connection"""
        try:
            headers = self.get_auth_headers()
            response = requests.get(
                f"{self.base_url}/rest/api/user/current",
                headers=headers,
                timeout=30
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Confluence connection test failed: {e}")
            return False
