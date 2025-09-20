"""
FastAPI main application for Auto Slide Generator.
A backend API that clones the core functionality of Gamma.app.
"""
import os
import logging
import asyncio
import base64
import io
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uvicorn
import time

from app.schemas import (
    PresentationInput, PresentationResponse, ErrorResponse,
    PresentationOutline, UserOutlineInput,
    PreviewResponse, RefreshTTLInput, RefreshTTLResponse,
    GoogleLoginResponse, GoogleCallbackResponse,
    UploadToDriveInput, UploadToDriveResponse,
    ExportInput,
    DraftInput, DraftResponse
)
from app.services.ai_generator import generate_outline, retry_generation
from app.services.template_manager import template_manager
from app.services.validator import validate_outline, check_content_quality, auto_fix_outline
from app.services.pptx_builder import build_pptx
from app.services.refine_outline import parse_and_refine_outline
from app.services.google_auth import get_authorization_url, handle_oauth_callback, validate_access_token
from app.services.drive_uploader import upload_pptx_to_drive, create_drive_folder, list_drive_folders, export_to_drive
from app.services.cache_service import cache_service
from app.services import draft_service
from app.utils.file_utils import (
    get_download_url, cleanup_old_files, get_file_info,
    validate_file_path, ensure_directory_exists
)
from templates.themes import get_available_themes

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)
logger = logging.getLogger(__name__)

# Set specific loggers to INFO level to ensure they work
logging.getLogger('app.services.image_handler').setLevel(logging.INFO)
logging.getLogger('app.services.pptx_builder').setLevel(logging.INFO)
logging.getLogger('app.services.ai_generator').setLevel(logging.INFO)
logging.getLogger('app.services.template_manager').setLevel(logging.INFO)
logging.getLogger('app.services.refine_outline').setLevel(logging.INFO)
logging.getLogger('app.services.validator').setLevel(logging.INFO)

# Debug environment variables
logger.info(f"🔧 Loading environment variables...")
logger.info(f"🔑 GEMINI_API_KEY found: {'Yes' if os.getenv('GEMINI_API_KEY') else 'No'}")
if os.getenv('GEMINI_API_KEY'):
    api_key = os.getenv('GEMINI_API_KEY')
    logger.info(f"🔑 API Key preview: {api_key[:10]}...{api_key[-5:]}")
logger.info(f"📁 Current working directory: {os.getcwd()}")

# In-memory storage for presentations (for demo purposes)
# In production, use proper database
presentation_storage = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Auto Slide Generator API...")
    
    # Initialize cache service
    try:
        await cache_service.initialize()
        logger.info("Cache service initialized successfully")
    except Exception as e:
        logger.error(f"Cache service initialization failed: {e}")
    
    # Ensure required directories exist
    ensure_directory_exists("slides")
    ensure_directory_exists("temp")
    
    # Initialize database and create tables
    try:
        logger.info("Initializing database...")
        draft_service.init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        # Continue startup even if DB fails (for development)
    
    # Clean up old files on startup - DISABLED
    # cleanup_old_files()
    
    logger.info("API startup completed")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Auto Slide Generator API...")
    
    # Close cache service
    try:
        await cache_service.close()
        logger.info("Cache service closed successfully")
    except Exception as e:
        logger.error(f"Cache service shutdown failed: {e}")
    
    # Final cleanup - DISABLED
    # cleanup_old_files()
    
    logger.info("API shutdown completed")


# Create FastAPI app
app = FastAPI(
    title="Auto Slide Generator",
    description="AI-powered presentation generator inspired by Gamma.app",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # Log incoming request
    print(f"🌐 INCOMING REQUEST: {request.method} {request.url}")
    logger.info(f"🌐 {request.method} {request.url} - Started")
    
    # Process request
    response = await call_next(request)
    
    # Calculate and log response time
    process_time = time.time() - start_time
    print(f"🕒 REQUEST COMPLETED: {request.method} {request.url} - {response.status_code} - {process_time:.2f}s")
    logger.info(f"🕒 {request.method} {request.url} - {response.status_code} - {process_time:.2f}s")
    
    return response

# Mount static files for serving presentations
app.mount("/slides", StaticFiles(directory="slides"), name="slides")


@app.get("/", tags=["Health"])
async def read_root():
    """Root endpoint with API information."""
    return {
        "message": "Auto Slide Generator API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    try:
        # Check if we can access required environment variables
        env_status = {
            "gemini_api": bool(os.getenv("GEMINI_API_KEY")),
            "unsplash_api": bool(os.getenv("UNSPLASH_API_KEY"))
        }
        
        return {
            "status": "healthy",
            "timestamp": "",
            "environment": env_status,
            "available_themes": get_available_themes()
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Service unhealthy")


@app.get("/themes", tags=["Configuration"])
async def get_themes():
    """Get available presentation themes."""
    return {
        "themes": get_available_themes(),
        "default": "modern-blue"
    }


@app.post("/generate-presentation", response_model=PreviewResponse, tags=["Presentation"])
async def generate_presentation(
    request: PresentationInput,
    background_tasks: BackgroundTasks
):
    """
    Generate a PowerPoint presentation outline from a text prompt.
    
    This endpoint takes a presentation prompt and generates a complete outline
    with AI-generated content for frontend rendering. The PPTX bytes are cached
    in Redis/memory with 15-minute TTL for later export.
    """
    try:
        # Add explicit print to ensure we see the request
        print("=" * 80)
        print("🔥 DIRECT PRINT: API ENDPOINT HIT - GENERATE PRESENTATION")
        print(f"🔥 PROMPT: {request.prompt}")
        print(f"🔥 SLIDES: {request.num_slides}")
        print(f"🔥 THEME: {request.theme}")
        print("=" * 80)
        
        logger.info("=" * 60)
        logger.info("🚀 API CALL RECEIVED - GENERATE PRESENTATION")
        logger.info(f"📝 Prompt: {request.prompt}")
        logger.info(f"📊 Slides: {request.num_slides}")
        logger.info(f"🎨 Theme: {request.theme}")
        logger.info("=" * 60)
        
        logger.info(f"Generating presentation for prompt: {request.prompt[:50]}...")
        
        # Validate theme
        available_themes = get_available_themes()
        if request.theme not in available_themes:
            logger.warning(f"Invalid theme '{request.theme}', using default")
            theme = "modern-blue"
        else:
            theme = request.theme
        
        # Generate outline using AI
        logger.info("Generating content outline...")
        raw_outline = await retry_generation(
            request.prompt, 
            request.num_slides, 
            theme,
            request.additional_info,
            max_retries=2
        )
        
        # Validate and clean the outline
        logger.info("Validating outline...")
        try:
            validated_outline = validate_outline(raw_outline)
            
            # Auto-fix common issues
            fixed_outline = auto_fix_outline(validated_outline)
            
            # Check content quality
            warnings = check_content_quality(fixed_outline)
            if warnings:
                logger.info(f"Content quality warnings: {warnings}")
            
        except Exception as e:
            logger.error(f"Outline validation failed: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Generated content validation failed: {str(e)}"
            )
        
        # Generate unique presentation ID
        presentation_id = str(uuid.uuid4())
        
        # Build PowerPoint presentation in memory
        logger.info("Building PowerPoint presentation...")
        try:
            # Get PPTX as BytesIO stream
            pptx_stream = await build_pptx(fixed_outline, theme)
            pptx_bytes = pptx_stream.getvalue()
        except Exception as e:
            logger.error(f"PPTX building failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Presentation generation failed: {str(e)}"
            )
        
        # Cache PPTX bytes with 15-minute TTL
        logger.info(f"Caching PPTX bytes for presentation {presentation_id}")
        cache_success = await cache_service.cache_pptx_bytes(
            presentation_id, 
            pptx_bytes, 
            ttl=900  # 15 minutes
        )
        
        if not cache_success:
            logger.warning("Failed to cache PPTX bytes, but continuing with response")
        
        # Store presentation info for compatibility (optional, can be removed)
        presentation_storage[presentation_id] = {
            "pptx_stream": io.BytesIO(pptx_bytes),
            "outline": fixed_outline,
            "theme": theme,
            "filename": f"presentation_{presentation_id[:8]}.pptx",
            "created_at": time.time()
        }
        
        logger.info(f"Presentation generated successfully")
        logger.info(f"💾 Cached with ID: {presentation_id}")
        
        # Return JSON outline for frontend rendering
        return PreviewResponse(
            status="success",
            outline=fixed_outline,
            presentation_id=presentation_id
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in generate_presentation: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.get("/presentation/{filename}", tags=["Presentation"])
async def download_presentation(filename: str):
    """
    Download a generated presentation file.
    
    Args:
        filename: Name of the presentation file to download
    """
    try:
        filepath = os.path.join("slides", filename)
        
        # Validate file path and existence
        if not validate_file_path(filepath):
            raise HTTPException(
                status_code=404,
                detail="Presentation file not found"
            )
        
        # Get file info
        file_info = get_file_info(filepath)
        
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(file_info.get("size_bytes", 0))
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading file {filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Error downloading presentation"
        )


@app.post("/validate-outline", tags=["Development"])
async def validate_outline_endpoint(outline: dict):
    """
    Validate a presentation outline (for development/testing).
    
    This endpoint allows testing the outline validation without generating a full presentation.
    """
    try:
        validated_outline = validate_outline(outline)
        warnings = check_content_quality(validated_outline)
        
        return {
            "status": "valid",
            "outline": validated_outline,
            "warnings": warnings
        }
        
    except Exception as e:
        logger.error(f"Outline validation error: {str(e)}")
        return {
            "status": "invalid",
            "error": str(e)
        }


@app.delete("/cleanup", tags=["Administration"])
async def cleanup_files():
    """
    Manual cleanup of old presentation files.
    
    This endpoint allows manual cleanup of files older than 24 hours.
    """
    try:
        deleted_count = cleanup_old_files()
        return {
            "status": "success",
            "deleted_files": deleted_count,
            "message": f"Cleaned up {deleted_count} old files"
        }
    except Exception as e:
        logger.error(f"Cleanup error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Cleanup failed: {str(e)}"
        )


@app.post("/generate-from-outline", response_model=PreviewResponse, tags=["Presentation"])
async def generate_from_outline(input_data: UserOutlineInput):
    """
    Generate presentation outline from user-provided outline.
    
    This endpoint allows users to provide their own outline (as text or JSON),
    specify the desired number of slides, and the system will refine/expand 
    the outline to match that number while maintaining the original meaning.
    
    Returns JSON outline for frontend rendering and caches PPTX bytes with TTL.
    """
    try:
        logger.info(f"🚀 Starting outline-based generation...")
        logger.info(f"📊 Input: {input_data.num_slides} slides, theme: {input_data.theme}")
        logger.info(f"📝 Outline type: {'text' if isinstance(input_data.outline, str) else 'JSON'}")
        if input_data.additional_info:
            logger.info(f"💡 Additional info: {input_data.additional_info[:100]}...")
        
        # Step 1: Parse and refine the outline
        logger.info("🔄 Processing and refining outline...")
        refined_outline = parse_and_refine_outline(
            outline=input_data.outline,
            num_slides=input_data.num_slides,
            theme=input_data.theme,
            additional_info=input_data.additional_info
        )
        
        # Step 2: Validate the refined outline
        logger.info("✅ Validating refined outline...")
        try:
            validated_outline = validate_outline(refined_outline)
            
            # Auto-fix common issues
            fixed_outline = auto_fix_outline(validated_outline)
            if fixed_outline:
                refined_outline = fixed_outline
                logger.info("✅ Auto-fix applied successfully")
            else:
                refined_outline = validated_outline
                
        except Exception as e:
            logger.error(f"Outline validation failed: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Outline validation failed: {str(e)}"
            )
        
        # Step 3: Generate unique presentation ID
        presentation_id = str(uuid.uuid4())
        
        # Step 4: Build PPTX presentation in memory
        logger.info("🏗️ Building PowerPoint presentation...")
        pptx_stream = await build_pptx(refined_outline, input_data.theme)
        
        if not pptx_stream:
            raise HTTPException(
                status_code=500,
                detail="Failed to create presentation stream"
            )
        
        # Get PPTX bytes for caching
        pptx_bytes = pptx_stream.getvalue()
        
        # Step 5: Cache PPTX bytes with 15-minute TTL
        logger.info(f"Caching PPTX bytes for presentation {presentation_id}")
        cache_success = await cache_service.cache_pptx_bytes(
            presentation_id, 
            pptx_bytes, 
            ttl=900  # 15 minutes
        )
        
        if not cache_success:
            logger.warning("Failed to cache PPTX bytes, but continuing with response")
        
        # Step 6: Store presentation info for compatibility (optional)
        filename = f"presentation_{presentation_id[:8]}.pptx"
        presentation_storage[presentation_id] = {
            "pptx_stream": io.BytesIO(pptx_bytes),
            "outline": refined_outline,
            "theme": input_data.theme,
            "filename": filename,
            "created_at": time.time()
        }
        
        logger.info(f"✅ Presentation generated successfully")
        logger.info(f"💾 Cached with ID: {presentation_id}")
        
        # Return JSON outline for frontend rendering
        return PreviewResponse(
            status="success",
            outline=refined_outline,
            presentation_id=presentation_id
        )
        
    except ValueError as ve:
        logger.error(f"Validation error: {str(ve)}")
        raise HTTPException(
            status_code=400,
            detail=str(ve)
        )
    except Exception as e:
        logger.error(f"Unexpected error in generate_from_outline: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {str(e)}"
        )


@app.get("/debug/templates")
async def debug_templates():
    """Debug endpoint to show available templates."""
    try:
        from app.services.template_manager import template_manager
        templates_info = template_manager.get_templates_info()
        return {
            "status": "success",
            "data": templates_info,
            "message": f"Found {len(templates_info)} templates in samples folder"
        }
    except Exception as e:
        logger.error(f"Error getting templates info: {e}")
        return ErrorResponse(
            status="error",
            message=f"Error getting templates: {str(e)}",
            error_code="TEMPLATE_ERROR"
        )


@app.get("/debug/random-template")
async def debug_random_template():
    """Debug endpoint to get a random template."""
    try:
        from app.services.template_manager import template_manager
        random_template = template_manager.get_random_template()
        template_name = random_template.get('_template_name', 'unknown')
        return {
            "status": "success",
            "data": {
                "template_name": template_name,
                "slide_count": len(random_template.get('slides', [])),
                "theme": random_template.get('theme', 'unknown'),
                "title": random_template.get('title', 'unknown'),
                "full_template": random_template
            },
            "message": f"Random template selected: {template_name}"
        }
    except Exception as e:
        logger.error(f"Error getting random template: {e}")
        return ErrorResponse(
            status="error",
            message=f"Error getting random template: {str(e)}",
            error_code="TEMPLATE_ERROR"
        )


@app.post("/refresh-ttl", response_model=RefreshTTLResponse, tags=["Presentation"])
async def refresh_ttl(request: RefreshTTLInput):
    """
    Refresh TTL for cached PPTX bytes.
    
    This endpoint allows frontend to extend the cache time for a presentation
    by another 15 minutes, useful when user wants to continue editing.
    """
    try:
        # Validate presentation_id format (should be UUID)
        try:
            uuid.UUID(request.presentation_id)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid presentation ID format"
            )
        
        logger.info(f"Refreshing TTL for presentation {request.presentation_id}")
        
        # Refresh TTL in cache service
        success = await cache_service.refresh_ttl(request.presentation_id, ttl=900)
        
        if success:
            logger.info(f"✅ TTL refreshed successfully for {request.presentation_id}")
            return RefreshTTLResponse(
                status="success",
                message="TTL refreshed"
            )
        else:
            logger.warning(f"❌ Failed to refresh TTL for {request.presentation_id} - key not found")
            raise HTTPException(
                status_code=404,
                detail="Presentation not found or expired"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in refresh_ttl: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.get("/export-pptx/{presentation_id}", tags=["Presentation"])
async def export_pptx(presentation_id: str):
    """
    Export cached PPTX bytes as downloadable file.
    
    This endpoint retrieves the cached PPTX bytes for a presentation
    and returns them as a downloadable file.
    """
    try:
        # Validate presentation_id format
        try:
            uuid.UUID(presentation_id)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid presentation ID format"
            )
        
        logger.info(f"Exporting PPTX for presentation {presentation_id}")
        
        # Get PPTX bytes from cache
        pptx_bytes = await cache_service.get_pptx_bytes(presentation_id)
        
        if pptx_bytes is None:
            logger.warning(f"❌ PPTX bytes not found for {presentation_id}")
            raise HTTPException(
                status_code=404,
                detail="Presentation not found or expired"
            )
        
        # Refresh TTL on access (optional but user-friendly)
        await cache_service.refresh_ttl(presentation_id, ttl=900)
        
        # Create filename
        filename = f"presentation_{presentation_id[:8]}.pptx"
        
        logger.info(f"✅ Serving PPTX file: {filename} ({len(pptx_bytes)} bytes)")
        
        # Return PPTX bytes as streaming response
        return StreamingResponse(
            io.BytesIO(pptx_bytes),
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(pptx_bytes))
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in export_pptx: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )


# Google OAuth and Drive Upload Endpoints

@app.get("/auth/google", response_model=GoogleLoginResponse, tags=["Google Integration"])
async def google_login():
    """
    Initiate Google OAuth login for accessing Google Drive.
    
    Returns a redirect URL that the frontend should redirect the user to.
    """
    try:
        logger.info("🔐 Initiating Google OAuth login")
        
        authorization_url, state = get_authorization_url()
        
        logger.info(f"🔗 Generated authorization URL with state: {state[:10]}...")
        
        return GoogleLoginResponse(
            redirect_url=authorization_url,
            state=state
        )
        
    except Exception as e:
        logger.error(f"Error initiating Google login: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initiate Google login: {str(e)}"
        )


@app.get("/auth/google/callback", tags=["Google Integration"])
async def google_oauth_callback(code: str, state: str):
    """
    Handle Google OAuth callback after user authorization.
    
    Args:
        code: Authorization code from Google
        state: State parameter for security verification
    """
    try:
        logger.info(f"🔄 Handling Google OAuth callback")
        logger.info(f"📝 Code: {code[:20]}..." if code else "No code")
        logger.info(f"🔐 State: {state[:10]}..." if state else "No state")
        
        if not code:
            raise HTTPException(status_code=400, detail="Authorization code is required")
        
        if not state:
            logger.warning("⚠️ No state parameter provided, but continuing...")
        
        # Handle OAuth callback and get tokens
        token_data = handle_oauth_callback(code, state)
        
        logger.info(f"✅ OAuth callback successful for user: {token_data.get('user_email')}")
        logger.info(f"🔑 Access token received: {token_data.get('access_token')[:20] if token_data.get('access_token') else 'None'}...")
        
        # Return token data with clear instructions
        return {
            **token_data,
            "instructions": {
                "next_step": "Use the access_token to upload presentations to Google Drive",
                "upload_endpoint": "/upload-to-drive",
                "test_endpoint": "/debug/tokens"
            }
        }
        
    except ValueError as e:
        logger.error(f"❌ OAuth callback validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Error handling OAuth callback: {str(e)}")
        logger.error(f"📊 Error details: code={code[:20] if code else 'None'}, state={state[:10] if state else 'None'}")
        raise HTTPException(
            status_code=500,
            detail=f"OAuth callback failed: {str(e)}"
        )


@app.post("/upload-to-drive", response_model=UploadToDriveResponse, tags=["Google Integration"])
async def upload_presentation_to_drive(request: UploadToDriveInput):
    """
    Upload a previously generated presentation to Google Drive.
    
    Args:
        request: Upload request containing presentation ID, access token, and optional folder ID
    """
    try:
        logger.info(f"📤 Uploading presentation to Google Drive: {request.presentation_id}")
        
        # Validate access token
        user_info = validate_access_token(request.access_token)
        if not user_info:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token"
            )
        
        logger.info(f"👤 Authenticated user: {user_info.get('user_email')}")
        
        # Validate presentation_id format
        try:
            uuid.UUID(request.presentation_id)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid presentation ID format"
            )
        
        # Get PPTX bytes from cache first
        pptx_bytes = await cache_service.get_pptx_bytes(request.presentation_id)
        
        if pptx_bytes is None:
            # Fallback to presentation_storage for backwards compatibility
            presentation = presentation_storage.get(request.presentation_id)
            if not presentation:
                raise HTTPException(
                    status_code=404,
                    detail=f"Presentation not found or expired: {request.presentation_id}"
                )
            
            # Handle old storage format
            if 'pptx_stream' in presentation:
                pptx_stream = presentation['pptx_stream']
                pptx_stream.seek(0)
                pptx_bytes = pptx_stream.getvalue()
                logger.info("Using stored PPTX stream from memory storage")
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Presentation data not available"
                )
        else:
            logger.info("Retrieved PPTX bytes from cache")
        
        # Create BytesIO stream for upload
        pptx_stream = io.BytesIO(pptx_bytes)
        
        # Refresh TTL on access
        await cache_service.refresh_ttl(request.presentation_id, ttl=900)
        
        # Upload to Google Drive
        upload_result = upload_pptx_to_drive(
            pptx_stream=pptx_stream,
            access_token=request.access_token,
            file_name=request.file_name,
            folder_id=request.folder_id
        )
        
        logger.info(f"✅ Successfully uploaded to Google Drive: {upload_result['file_id']}")
        
        return UploadToDriveResponse(
            status="success",
            drive_link=upload_result['drive_link'],
            file_id=upload_result['file_id'],
            file_name=upload_result['file_name']
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except ValueError as e:
        logger.error(f"Upload validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error uploading to Google Drive: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )


@app.post("/export-to-drive", tags=["Google Integration"])
async def export_pptx_to_drive(request: ExportInput):
    """
    Export PPTX bytes directly to Google Drive.
    
    This endpoint receives base64-encoded PPTX bytes and uploads them directly to
    the user's Google Drive without saving to disk.
    
    Args:
        request: Export request containing base64 PPTX bytes, access token, and optional folder ID
    """
    try:
        logger.info(f"📤 Exporting PPTX bytes to Google Drive")
        
        # Validate access token
        from app.services.google_auth import validate_access_token
        user_info = validate_access_token(request.access_token)
        if not user_info:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token"
            )
        
        logger.info(f"👤 Authenticated user: {user_info.get('email', 'Unknown')}")
        
        # Decode base64 PPTX bytes
        try:
            pptx_data = base64.b64decode(request.pptx_bytes)
            pptx_stream = io.BytesIO(pptx_data)
        except Exception as e:
            logger.error(f"Failed to decode base64 PPTX data: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail="Invalid base64 encoded PPTX data"
            )
        
        # Upload to Google Drive
        try:
            drive_link = export_to_drive(
                pptx_stream=pptx_stream,
                access_token=request.access_token,
                file_name=request.file_name,
                folder_id=request.folder_id
            )
            
            logger.info(f"✅ Successfully exported to Google Drive: {drive_link}")
            
            return {
                "status": "success",
                "drive_link": drive_link,
                "file_name": request.file_name
            }
            
        except Exception as e:
            logger.error(f"Failed to export to Google Drive: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to export to Google Drive: {str(e)}"
            )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in export_to_drive: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )


@app.get("/drive/folders", tags=["Google Integration"])
async def list_user_drive_folders(access_token: str):
    """
    List user's Google Drive folders.
    
    Args:
        access_token: Valid Google access token
    """
    try:
        logger.info("📁 Listing Google Drive folders")
        
        # Validate access token
        user_info = validate_access_token(access_token)
        if not user_info:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token"
            )
        
        # List folders
        result = list_drive_folders(access_token, limit=20)
        
        logger.info(f"📁 Found {result['count']} folders")
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Drive folders list error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error listing Drive folders: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list folders: {str(e)}"
        )


@app.post("/drive/create-folder", tags=["Google Integration"])
async def create_presentation_folder(access_token: str, folder_name: str = "Presentations"):
    """
    Create a new folder in Google Drive for presentations.
    
    Args:
        access_token: Valid Google access token
        folder_name: Name for the new folder
    """
    try:
        logger.info(f"📁 Creating Google Drive folder: {folder_name}")
        
        # Validate access token
        user_info = validate_access_token(access_token)
        if not user_info:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token"
            )
        
        # Create folder
        result = create_drive_folder(access_token, folder_name)
        
        logger.info(f"📁 Created folder: {result['folder_id']}")
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Drive folder creation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating Drive folder: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create folder: {str(e)}"
        )


@app.get("/debug/tokens", tags=["Debug"])
async def debug_tokens():
    """Debug endpoint to see stored tokens and test Google OAuth configuration."""
    try:
        from app.services.google_auth import token_storage
        import os
        
        # Check environment variables
        env_check = {
            "GOOGLE_CLIENT_ID": bool(os.getenv('GOOGLE_CLIENT_ID')),
            "GOOGLE_CLIENT_SECRET": bool(os.getenv('GOOGLE_CLIENT_SECRET')),
            "GOOGLE_REDIRECT_URI": os.getenv('GOOGLE_REDIRECT_URI'),
            "GEMINI_API_KEY": bool(os.getenv('GEMINI_API_KEY'))
        }
        
        # Check stored tokens
        token_info = {}
        for k, v in token_storage.items():
            token_info[k] = {
                "email": v.get("user_email"), 
                "name": v.get("user_name"),
                "has_access_token": bool(v.get("access_token")),
                "access_token_preview": f"{v.get('access_token', '')[:20]}..." if v.get('access_token') else None,
                "has_refresh_token": bool(v.get("refresh_token")),
                "expires_in": v.get("expires_in")
            }
        
        return {
            "status": "success",
            "environment_config": env_check,
            "stored_tokens_count": len(token_storage),
            "tokens": token_info,
            "oauth_flow_url": "/auth/google",
            "test_instructions": {
                "step_1": "Call GET /auth/google to get authorization URL",
                "step_2": "Visit the authorization URL in browser",
                "step_3": "After Google redirect, check this endpoint again for tokens"
            }
        }
    except Exception as e:
        logger.error(f"Debug tokens error: {str(e)}")
        return {
            "status": "error", 
            "error": str(e), 
            "tokens": {},
            "message": "Error accessing token storage"
        }


@app.get("/debug/presentations", tags=["Debug"])
async def debug_presentations():
    """Debug endpoint to see stored presentations."""
    return {
        "stored_presentations": len(presentation_storage),
        "presentations": {
            k: {
                "title": v.get("outline", {}).get("title", "Unknown"),
                "theme": v.get("outline", {}).get("theme", "Unknown"),
                "slides_count": len(v.get("outline", {}).get("slides", [])),
                "file_path": v.get("file_path")
            }
            for k, v in presentation_storage.items()
        }
    }


# Draft Management Endpoints

@app.post("/api/draft", tags=["Draft Management"])
async def save_draft(input_data: DraftInput):
    """
    Save or update a draft for the user.
    
    Args:
        input_data: Draft input containing email and content
        
    Returns:
        Success message or error
    """
    try:
        logger.info(f"💾 Saving draft for email: {input_data.email}")
        logger.info(f"📄 Content length: {len(input_data.content)} characters")
        
        # Save draft to database
        success = draft_service.save_draft(input_data.email, input_data.content)
        
        if success:
            logger.info(f"✅ Draft saved successfully for: {input_data.email}")
            return {
                "status": "success",
                "message": "Draft saved successfully"
            }
        else:
            logger.warning(f"⚠️ Draft save operation returned False for: {input_data.email}")
            raise HTTPException(
                status_code=500,
                detail="Draft save operation failed"
            )
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"❌ Error saving draft for {input_data.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save draft: {str(e)}"
        )


@app.get("/api/draft", response_model=DraftResponse, tags=["Draft Management"])
async def get_draft(email: str = Query(..., description="User's email address")):
    """
    Retrieve a draft for the user.
    
    Args:
        email: User's email address
        
    Returns:
        Draft data or empty content if not found
    """
    try:
        logger.info(f"📖 Retrieving draft for email: {email}")
        
        # Get draft from database
        draft_data = draft_service.get_draft(email)
        
        if draft_data:
            logger.info(f"✅ Draft found for: {email}")
            return DraftResponse(**draft_data)
        else:
            logger.info(f"📭 No draft found for: {email}")
            return DraftResponse(
                email=email,
                content="",
                created_at="",
                updated_at=""
            )
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving draft for {email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve draft: {str(e)}"
        )


@app.delete("/api/draft", tags=["Draft Management"])
async def delete_draft(email: str = Query(..., description="User's email address")):
    """
    Delete a draft for the user.
    
    Args:
        email: User's email address
        
    Returns:
        Success message or error
    """
    try:
        logger.info(f"🗑️ Deleting draft for email: {email}")
        
        # Delete draft from database
        success = draft_service.delete_draft(email)
        
        if success:
            logger.info(f"✅ Draft deleted successfully for: {email}")
            return {
                "status": "success",
                "message": "Draft deleted successfully"
            }
        else:
            logger.info(f"📭 No draft found to delete for: {email}")
            return {
                "status": "success",
                "message": "No draft found to delete"
            }
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting draft for {email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete draft: {str(e)}"
        )


@app.get("/debug/drafts", tags=["Debug"])
async def debug_drafts():
    """Debug endpoint to see all stored drafts."""
    try:
        logger.info("🔍 Retrieving all drafts for debug")
        
        drafts = draft_service.get_all_drafts()
        
        return {
            "status": "success",
            "drafts_count": len(drafts),
            "drafts": drafts,
            "message": f"Found {len(drafts)} drafts in database"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving all drafts: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "drafts": []
        }


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors."""
    return ErrorResponse(
        status="error",
        message="Resource not found",
        error_code="NOT_FOUND"
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(exc)}")
    return ErrorResponse(
        status="error",
        message="Internal server error",
        error_code="INTERNAL_ERROR"
    )


# Development server
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
