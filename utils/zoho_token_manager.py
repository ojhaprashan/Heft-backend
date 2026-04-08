"""
Zoho Token Manager - Handles OAuth token refresh and storage
"""
import httpx
from datetime import datetime, timedelta
from os import getenv
import json


class ZohoTokenManager:
    def __init__(self):
        self.client_id = getenv("ZOHO_CLIENT_ID")
        self.client_secret = getenv("ZOHO_CLIENT_SECRET")
        self.refresh_token = getenv("ZOHO_REFRESH_TOKEN")
        self.access_token = None
        self.token_expiry = None
        
        # Define both domains
        self.api_domain = getenv("ZOHO_API_DOMAIN", "https://www.zohoapis.in")
        self.accounts_domain = getenv("ZOHO_ACCOUNTS_DOMAIN", "https://accounts.zoho.in")
        
        print("[INFO] Token Manager initialized - Using REAL Zoho credentials")

    async def get_access_token(self) -> str:
        """
        Get valid access token from Zoho
        Refreshes if expired or not available
        """
        if self.access_token and self.token_expiry:
            # Check if token is still valid (with 5 min buffer)
            if datetime.now() < (self.token_expiry - timedelta(minutes=5)):
                return self.access_token

        # Refresh token
        await self._refresh_access_token()
        return self.access_token

    async def _refresh_access_token(self):
        """
        Refresh the access token using refresh token
        """
        if not self.refresh_token:
            raise Exception("ZOHO_REFRESH_TOKEN not configured in .env")

        # FIX: Use accounts_domain instead of api_domain
        url = f"{self.accounts_domain}/oauth/v2/token"
        
        payload = {
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "refresh_token",
        }

        try:
            print("[INFO] 🔄 Requesting REAL Zoho access token...")
            print(f"[INFO] 📍 Token endpoint: {url}")
            print(f"[INFO] 🔑 Client ID: {self.client_id[:30]}..." if self.client_id else "[ERROR] Missing Client ID")
            print(f"[INFO] 🔑 Using refresh token: {self.refresh_token[:30]}..." if self.refresh_token else "[ERROR] Missing Refresh Token")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, data=payload)
                
                print(f"[INFO] 📄 Zoho response status: {response.status_code}")
                print(f"[INFO] 📄 Response headers: {dict(response.headers)}")
                print(f"[INFO] 📄 Response body: {response.text[:500]}")
                
                if response.status_code == 400:
                    try:
                        error_response = response.json()
                        error_code = error_response.get("error", "Unknown error")
                        error_desc = error_response.get("error_description", "No description")
                        print(f"[ERROR] ❌ Zoho returned 400 - {error_code}: {error_desc}")
                        print(f"[ERROR] ⚠️  This usually means:")
                        print(f"[ERROR]    - Refresh token has EXPIRED")
                        print(f"[ERROR]    - Client ID/Secret are INVALID")
                        print(f"[ERROR]    - Application is not authorized")
                        raise Exception(f"Invalid Credentials: {error_code} - {error_desc}")
                    except Exception as json_err:
                        print(f"[ERROR] ❌ Could not parse Zoho error response: {response.text}")
                        raise Exception(f"Zoho 400 error (invalid credentials): {response.text}")
                
                if response.status_code != 200:
                    print(f"[ERROR] ❌ Zoho API returned {response.status_code}")
                    print(f"[ERROR] Response: {response.text}")
                    response.raise_for_status()

                try:
                    data = response.json()
                except Exception as json_err:
                    print(f"[ERROR] ❌ Could not parse JSON response: {response.text}")
                    raise Exception(f"Invalid JSON response from Zoho: {response.text}")
                
                self.access_token = data.get("access_token")
                
                if not self.access_token:
                    print(f"[ERROR] ❌ No access token in response: {data}")
                    raise Exception(f"No access token returned by Zoho: {data}")
                
                # Token expires in 1 hour (3600 seconds)
                expires_in = data.get("expires_in", 3600)
                self.token_expiry = datetime.now() + timedelta(seconds=expires_in)
                
                print(f"[SUCCESS] ✅ Zoho access token obtained successfully!")
                print(f"[INFO] 🔑 Token: {self.access_token[:30]}...")
                print(f"[INFO] ⏱️  Expires at: {self.token_expiry}")
                
        except httpx.HTTPError as e:
            error_msg = f"HTTP error during token refresh: {str(e)}"
            print(f"[ERROR] ❌ {error_msg}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[ERROR] 📄 Response: {e.response.text}")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Failed to refresh Zoho token: {str(e)}"
            print(f"[ERROR] ❌ {error_msg}")
            raise Exception(error_msg)

    def get_headers(self, access_token: str) -> dict:
        """
        Get headers for Zoho API requests
        """
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }


# Global token manager instance
_token_manager = None


def get_token_manager() -> ZohoTokenManager:
    global _token_manager
    if _token_manager is None:
        _token_manager = ZohoTokenManager()
    return _token_manager