"""
Google OAuth2 authentication service for accessing Google Drive API.
"""
import os
import secrets
import logging
import requests
from typing import Dict, Tuple, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
import googleapiclient.discovery

logger = logging.getLogger(__name__)

# OAuth2 scopes for Google Drive access
SCOPES = [
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile'
]

# In-memory token storage (for demo purposes)
# In production, use proper session management or database
token_storage: Dict[str, Dict] = {}


def get_google_oauth_flow() -> Flow:
    """
    Create and configure Google OAuth2 flow.
    
    Returns:
        Configured Flow object
    """
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
    redirect_uri = os.getenv('GOOGLE_REDIRECT_URI')
    
    if not all([client_id, client_secret, redirect_uri]):
        raise ValueError("Missing Google OAuth configuration. Check GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI in .env file")
    
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri]
            }
        },
        scopes=SCOPES
    )
    flow.redirect_uri = redirect_uri
    
    return flow


def get_authorization_url() -> Tuple[str, str]:
    """
    Generate Google OAuth authorization URL.
    
    Returns:
        Tuple of (authorization_url, state)
    """
    try:
        flow = get_google_oauth_flow()
        
        # Generate secure state parameter
        state = secrets.token_urlsafe(32)
        
        authorization_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=state,
            prompt='consent'  # Force consent to get refresh token
        )
        
        logger.info(f"Generated authorization URL with state: {state}")
        return authorization_url, state
        
    except Exception as e:
        logger.error(f"Error generating authorization URL: {str(e)}")
        raise


def handle_oauth_callback(authorization_code: str, state: str) -> Dict[str, any]:
    """
    Handle OAuth callback and exchange authorization code for tokens.
    
    Args:
        authorization_code: Authorization code from Google
        state: State parameter for security verification
        
    Returns:
        Dictionary containing user info and token data
    """
    try:
        import requests
        from google.oauth2.credentials import Credentials
        
        # Get OAuth configuration
        client_id = os.getenv('GOOGLE_CLIENT_ID')
        client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
        redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', "http://localhost:8000/auth/google/callback")
        
        if not all([client_id, client_secret]):
            raise ValueError("Missing Google OAuth configuration")
        
        logger.info(f"🔄 Exchanging authorization code for tokens...")
        logger.info(f"🔑 Client ID: {client_id[:20]}...")
        logger.info(f"🔗 Redirect URI: {redirect_uri}")
        
        # Manually exchange authorization code for tokens to avoid scope validation
        token_url = "https://oauth2.googleapis.com/token"
        
        token_data = {
            'code': authorization_code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        # Make direct POST request to Google's token endpoint
        response = requests.post(token_url, data=token_data)
        
        if response.status_code != 200:
            logger.error(f"❌ Token exchange failed: {response.status_code}")
            logger.error(f"❌ Response: {response.text}")
            raise ValueError(f"Token exchange failed: {response.text}")
        
        token_response = response.json()
        logger.info(f"✅ Token exchange successful")
        logger.info(f"🔑 Access token received: {token_response.get('access_token', '')[:20]}...")
        
        # Create credentials object
        credentials = Credentials(
            token=token_response.get('access_token'),
            refresh_token=token_response.get('refresh_token'),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=token_response.get('scope', '').split()
        )
        
        # Get user info
        user_info = get_user_info(credentials)
        
        # Store token in memory (use session ID or user ID in production)
        token_data = {
            'access_token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'expires_in': 3600,  # 1 hour default
            'user_email': user_info.get('email'),
            'user_name': user_info.get('name'),
            'user_info': user_info,
            'credentials': credentials
        }
        
        # Store with user email as key (in production, use proper session management)
        user_email = user_info.get('email', state)
        token_storage[user_email] = token_data
        
        logger.info(f"Successfully authenticated user: {user_info.get('email')}")
        
        return {
            'status': 'success',
            'access_token': credentials.token,
            'user_email': user_info.get('email'),
            'user_name': user_info.get('name'),
            'expires_in': 3600,
            'user_info': user_info,
            'message': 'Authentication successful'
        }
        
    except Exception as e:
        logger.error(f"Error handling OAuth callback: {str(e)}")
        raise


def get_user_info(credentials: Credentials) -> Dict[str, any]:
    """
    Get user information from Google API.
    
    Args:
        credentials: Google OAuth2 credentials
        
    Returns:
        Dictionary containing user information
    """
    try:
        service = googleapiclient.discovery.build('oauth2', 'v2', credentials=credentials)
        user_info = service.userinfo().get().execute()
        
        return {
            'email': user_info.get('email'),
            'name': user_info.get('name'),
            'picture': user_info.get('picture'),
            'id': user_info.get('id')
        }
        
    except Exception as e:
        logger.error(f"Error getting user info: {str(e)}")
        return {}


def validate_access_token(access_token: str) -> Optional[Dict[str, any]]:
    """
    Validate Google access token and return user info.
    
    Args:
        access_token: Google access token to validate
        
    Returns:
        User info dictionary if valid, None if invalid
    """
    try:
        # Find token in storage
        for state, token_data in token_storage.items():
            if token_data.get('access_token') == access_token:
                # Create credentials object
                credentials = Credentials(
                    token=access_token,
                    refresh_token=token_data.get('refresh_token')
                )
                
                # Test token by making API call
                service = googleapiclient.discovery.build('oauth2', 'v2', credentials=credentials)
                user_info = service.userinfo().get().execute()
                
                if user_info:
                    logger.info(f"Token validated for user: {user_info.get('email')}")
                    return token_data
                
        logger.warning("Invalid or expired access token")
        return None
        
    except Exception as e:
        logger.error(f"Error validating access token: {str(e)}")
        return None


def get_drive_service(access_token: str) -> Optional[any]:
    """
    Create Google Drive service with access token.
    
    Args:
        access_token: Valid Google access token
        
    Returns:
        Google Drive service object or None if invalid token
    """
    try:
        # Find token data
        token_data = None
        for state, data in token_storage.items():
            if data.get('access_token') == access_token:
                token_data = data
                break
                
        if not token_data:
            logger.error("Token not found in storage")
            return None
            
        # Create credentials
        credentials = Credentials(
            token=access_token,
            refresh_token=token_data.get('refresh_token')
        )
        
        # Build Drive service
        service = googleapiclient.discovery.build('drive', 'v3', credentials=credentials)
        
        logger.info("Google Drive service created successfully")
        return service
        
    except Exception as e:
        logger.error(f"Error creating Drive service: {str(e)}")
        return None


def refresh_access_token(refresh_token: str) -> Optional[str]:
    """
    Refresh Google access token using refresh token.
    
    Args:
        refresh_token: Google refresh token
        
    Returns:
        New access token or None if refresh failed
    """
    try:
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.getenv('GOOGLE_CLIENT_ID'),
            client_secret=os.getenv('GOOGLE_CLIENT_SECRET')
        )
        
        # Refresh the token
        credentials.refresh(Request())
        
        logger.info("Access token refreshed successfully")
        return credentials.token
        
    except Exception as e:
        logger.error(f"Error refreshing access token: {str(e)}")
        return None
