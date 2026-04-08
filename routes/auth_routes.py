"""
Authentication Routes - OAuth flow for Zoho
"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse, JSONResponse
from controllers.auth_controller import AuthController


router = APIRouter(prefix="/api/auth", tags=["auth"])
auth_controller = AuthController()


@router.get("/login")
async def login():
    """
    Redirect user to Zoho OAuth for authentication
    """
    try:
        print("[INFO] 🔓 User initiated OAuth login...")
        auth_url = auth_controller.get_zoho_auth_url()
        return RedirectResponse(url=auth_url)
    except Exception as e:
        print(f"[ERROR] ❌ Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/callback")
async def callback(code: str = Query(...), organization_id: str = Query(None)):
    """
    Handle Zoho OAuth callback
    Exchange authorization code for refresh token
    """
    try:
        print(f"[INFO] 📨 Received OAuth callback with code: {code[:50]}...")
        
        result = await auth_controller.handle_callback(code)
        
        if not result.get("success"):
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": result.get("error"),
                    "message": "Failed to authenticate with Zoho. Please try again."
                }
            )
        
        html_response = f"""
        <html>
            <head>
                <title>Zoho Authentication Success</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
                    .container {{ background: white; padding: 30px; border-radius: 8px; max-width: 600px; margin: 0 auto; }}
                    .success {{ color: #27ae60; font-size: 18px; margin: 20px 0; }}
                    .token-box {{ background: #f9f9f9; padding: 15px; border-left: 4px solid #27ae60; margin: 20px 0; }}
                    .token-label {{ color: #7f8c8d; font-size: 12px; margin-top: 10px; }}
                    .token-value {{ font-family: monospace; background: #fff; padding: 10px; margin-top: 5px; border: 1px solid #bdc3c7; word-break: break-all; }}
                    .instructions {{ color: #34495e; margin: 20px 0; line-height: 1.6; }}
                    .step {{ margin: 15px 0; padding: 10px; background: #ecf0f1; border-radius: 4px; }}
                    .code {{ background: #f9f9f9; padding: 5px 10px; border-radius: 3px; font-family: monospace; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>✅ Zoho Authentication Successful!</h1>
                    
                    <div class="success">Your account has been authenticated and a new refresh token has been generated.</div>
                    
                    <div class="token-box">
                        <div class="token-label">Your New Refresh Token:</div>
                        <div class="token-value">{result.get('refresh_token')}</div>
                    </div>
                    
                    <div class="instructions">
                        <h3>Next Steps:</h3>
                        <div class="step">
                            <strong>Step 1:</strong> Copy the refresh token above (the long alphanumeric string)
                        </div>
                        <div class="step">
                            <strong>Step 2:</strong> Open your <span class="code">Backend/.env</span> file
                        </div>
                        <div class="step">
                            <strong>Step 3:</strong> Update the <span class="code">ZOHO_REFRESH_TOKEN</span> line with the new token
                        </div>
                        <div class="step">
                            <strong>Step 4:</strong> Save the file - the backend will automatically reload
                        </div>
                        <div class="step">
                            <strong>Step 5:</strong> Try syncing your inventory again!
                        </div>
                    </div>
                    
                    <p>🎉 Your Zoho Inventory is now ready to sync with your application!</p>
                </div>
            </body>
        </html>
        """
        
        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "refresh_token": result.get("refresh_token"),
                "access_token": result.get("access_token"),
                "message": "✅ Successfully authenticated! Copy the refresh_token to your .env file.",
                "html": html_response
            }
        )
        
    except Exception as e:
        print(f"[ERROR] ❌ Callback error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/token-status")
async def token_status():
    """
    Check current token status
    """
    try:
        from utils.zoho_token_manager import get_token_manager
        from datetime import datetime
        
        token_manager = get_token_manager()
        
        status = {
            "has_token": token_manager.access_token is not None,
            "token_expiry": str(token_manager.token_expiry) if token_manager.token_expiry else None,
            "is_expired": token_manager.token_expiry and datetime.now() > token_manager.token_expiry if token_manager.token_expiry else True,
            "client_id_configured": token_manager.client_id is not None,
            "refresh_token_configured": token_manager.refresh_token is not None,
        }
        
        return {
            "success": True,
            "status": status,
            "message": "Token status retrieved successfully"
        }
        
    except Exception as e:
        print(f"[ERROR] ❌ Token status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
