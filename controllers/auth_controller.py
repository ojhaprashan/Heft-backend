"""
OAuth Authentication Controller - Handles Zoho OAuth flow
"""
import httpx
from urllib.parse import urlencode
from os import getenv
import traceback


class AuthController:
    def __init__(self):
        self.client_id = getenv("ZOHO_CLIENT_ID")
        self.client_secret = getenv("ZOHO_CLIENT_SECRET")
        self.api_domain = getenv("ZOHO_API_DOMAIN", "https://www.zohoapis.in")
        
        # FIX: Add accounts domain for token generation
        self.accounts_domain = getenv("ZOHO_ACCOUNTS_DOMAIN", "https://accounts.zoho.in")
        
        self.redirect_uri = "http://localhost:8000/api/auth/callback"
        self.scope = "Inventory.sales.READ Inventory.sales.CREATE Inventory.sales.UPDATE Inventory.salesorder.READ"

    def get_zoho_auth_url(self) -> str:
        """
        Get the Zoho OAuth authorization URL for user to visit
        """
        params = {
            "client_id": self.client_id,
            "scope": self.scope,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "access_type": "offline",
            "prompt": "consent" # Added to ensure a refresh token is forced when generating a new token
        }
        
        # FIX: Use accounts_domain instead of api_domain
        auth_url = f"{self.accounts_domain}/oauth/v2/auth?{urlencode(params)}"
        print(f"[INFO] 🔗 OAuth URL generated: {auth_url}")
        return auth_url

    async def handle_callback(self, code: str) -> dict:
        """
        Handle Zoho OAuth callback - exchange auth code for refresh token
        """
        try:
            print(f"[INFO] 🔄 Received authorization code, exchanging for refresh token...")
            
            # FIX: Use accounts_domain instead of api_domain
            token_url = f"{self.accounts_domain}/oauth/v2/token"
            
            payload = {
                "code": code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": self.redirect_uri,
                "grant_type": "authorization_code",
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(token_url, data=payload)
                
                if response.status_code != 200:
                    error_text = response.text
                    print(f"[ERROR] ❌ Zoho OAuth error: {error_text}")
                    raise Exception(f"Zoho OAuth failed: {error_text}")
                
                data = response.json()
                
                access_token = data.get("access_token")
                refresh_token = data.get("refresh_token")
                
                if not refresh_token:
                    raise Exception(f"No refresh token in Zoho response: {data}")
                
                print(f"[SUCCESS] ✅ Got new refresh token from Zoho!")
                print(f"[INFO] 🔑 Refresh token: {refresh_token[:50]}...")
                
                return {
                    "success": True,
                    "refresh_token": refresh_token,
                    "access_token": access_token,
                    "message": "Successfully authenticated! Copy the refresh_token to your .env file."
                }
                
        except Exception as e:
            error_msg = f"OAuth callback error: {str(e)}"
            print(f"[ERROR] ❌ {error_msg}")
            print(f"[ERROR] {traceback.format_exc()}")
            return {
                "success": False,
                "error": error_msg
            }