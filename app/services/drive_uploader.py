"""
Google Drive upload service for uploading PPTX files.
"""
import io
import os
import logging
from typing import Optional, Dict, Any
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError
from .google_auth import get_drive_service

logger = logging.getLogger(__name__)


def upload_pptx_to_drive(
    pptx_stream: io.BytesIO,
    access_token: str,
    file_name: str = "presentation.pptx",
    folder_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Upload PPTX file to Google Drive.
    
    Args:
        pptx_stream: BytesIO stream containing PPTX data
        access_token: Valid Google access token
        file_name: Name for the uploaded file
        folder_id: Optional Google Drive folder ID
        
    Returns:
        Dictionary containing upload result
    """
    try:
        # Get Drive service
        drive_service = get_drive_service(access_token)
        if not drive_service:
            raise ValueError("Invalid access token or failed to create Drive service")
        
        # Ensure file name ends with .pptx
        if not file_name.endswith('.pptx'):
            file_name += '.pptx'
        
        # Prepare file metadata
        file_metadata = {
            'name': file_name,
            'description': 'Generated presentation from Auto Slide Generator'
        }
        
        # Add parent folder if specified
        if folder_id:
            file_metadata['parents'] = [folder_id]
            
        # Create media upload object
        pptx_stream.seek(0)  # Ensure we're at the beginning
        media = MediaIoBaseUpload(
            pptx_stream,
            mimetype='application/vnd.openxmlformats-officedocument.presentationml.presentation',
            resumable=True
        )
        
        logger.info(f"Uploading file: {file_name} to Google Drive")
        
        # Upload file
        result = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id,name,webViewLink,size'
        ).execute()
        
        file_id = result.get('id')
        web_view_link = result.get('webViewLink')
        file_size = result.get('size', 0)
        
        logger.info(f"File uploaded successfully: {file_id}, size: {file_size} bytes")
        
        return {
            'status': 'success',
            'file_id': file_id,
            'file_name': file_name,
            'drive_link': web_view_link,
            'size': int(file_size) if file_size else 0
        }
        
    except HttpError as e:
        logger.error(f"Google Drive API error: {e}")
        error_details = e.error_details[0] if e.error_details else {}
        
        if e.resp.status == 401:
            raise ValueError("Invalid or expired access token")
        elif e.resp.status == 403:
            raise ValueError("Insufficient permissions for Google Drive access")
        elif e.resp.status == 404 and folder_id:
            raise ValueError(f"Folder not found: {folder_id}")
        else:
            raise ValueError(f"Google Drive upload failed: {error_details.get('message', str(e))}")
            
    except Exception as e:
        logger.error(f"Unexpected error during upload: {str(e)}")
        raise ValueError(f"Upload failed: {str(e)}")


def export_to_drive(
    pptx_stream: io.BytesIO,
    access_token: str,
    file_name: str = "presentation.pptx",
    folder_id: Optional[str] = None
) -> str:
    """
    Export PPTX stream directly to Google Drive and return drive link.
    
    Args:
        pptx_stream: BytesIO stream containing PPTX data
        access_token: Valid Google access token
        file_name: Name for the uploaded file
        folder_id: Optional Google Drive folder ID
        
    Returns:
        Google Drive link to the uploaded file
    """
    try:
        result = upload_pptx_to_drive(pptx_stream, access_token, file_name, folder_id)
        return result['drive_link']
    except Exception as e:
        logger.error(f"Export to drive failed: {str(e)}")
        raise ValueError(f"Export to Google Drive failed: {str(e)}")


def create_drive_folder(
    access_token: str,
    folder_name: str,
    parent_folder_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a new folder in Google Drive.
    
    Args:
        access_token: Valid Google access token
        folder_name: Name for the new folder
        parent_folder_id: Optional parent folder ID
        
    Returns:
        Dictionary containing folder creation result
    """
    try:
        drive_service = get_drive_service(access_token)
        if not drive_service:
            raise ValueError("Invalid access token or failed to create Drive service")
        
        # Prepare folder metadata
        folder_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder',
            'description': 'Folder created by Auto Slide Generator'
        }
        
        # Add parent folder if specified
        if parent_folder_id:
            folder_metadata['parents'] = [parent_folder_id]
            
        logger.info(f"Creating folder: {folder_name}")
        
        # Create folder
        result = drive_service.files().create(
            body=folder_metadata,
            fields='id,name,webViewLink'
        ).execute()
        
        folder_id = result.get('id')
        web_view_link = result.get('webViewLink')
        
        logger.info(f"Folder created successfully: {folder_id}")
        
        return {
            'status': 'success',
            'folder_id': folder_id,
            'folder_name': folder_name,
            'drive_link': web_view_link
        }
        
    except HttpError as e:
        logger.error(f"Google Drive API error: {e}")
        error_details = e.error_details[0] if e.error_details else {}
        
        if e.resp.status == 401:
            raise ValueError("Invalid or expired access token")
        elif e.resp.status == 403:
            raise ValueError("Insufficient permissions for Google Drive access")
        else:
            raise ValueError(f"Folder creation failed: {error_details.get('message', str(e))}")
            
    except Exception as e:
        logger.error(f"Unexpected error during folder creation: {str(e)}")
        raise ValueError(f"Folder creation failed: {str(e)}")


def list_drive_folders(access_token: str, limit: int = 10) -> Dict[str, Any]:
    """
    List user's Google Drive folders.
    
    Args:
        access_token: Valid Google access token
        limit: Maximum number of folders to return
        
    Returns:
        Dictionary containing list of folders
    """
    try:
        drive_service = get_drive_service(access_token)
        if not drive_service:
            raise ValueError("Invalid access token or failed to create Drive service")
        
        logger.info("Listing Google Drive folders")
        
        # Query for folders only
        query = "mimeType='application/vnd.google-apps.folder' and trashed=false"
        
        result = drive_service.files().list(
            q=query,
            pageSize=limit,
            fields='files(id,name,webViewLink,createdTime)',
            orderBy='name'
        ).execute()
        
        folders = result.get('files', [])
        
        logger.info(f"Found {len(folders)} folders")
        
        return {
            'status': 'success',
            'folders': folders,
            'count': len(folders)
        }
        
    except HttpError as e:
        logger.error(f"Google Drive API error: {e}")
        error_details = e.error_details[0] if e.error_details else {}
        
        if e.resp.status == 401:
            raise ValueError("Invalid or expired access token")
        elif e.resp.status == 403:
            raise ValueError("Insufficient permissions for Google Drive access")
        else:
            raise ValueError(f"Failed to list folders: {error_details.get('message', str(e))}")
            
    except Exception as e:
        logger.error(f"Unexpected error during folder listing: {str(e)}")
        raise ValueError(f"Failed to list folders: {str(e)}")


def get_file_info(access_token: str, file_id: str) -> Dict[str, Any]:
    """
    Get information about a specific file in Google Drive.
    
    Args:
        access_token: Valid Google access token
        file_id: Google Drive file ID
        
    Returns:
        Dictionary containing file information
    """
    try:
        drive_service = get_drive_service(access_token)
        if not drive_service:
            raise ValueError("Invalid access token or failed to create Drive service")
        
        logger.info(f"Getting file info for: {file_id}")
        
        result = drive_service.files().get(
            fileId=file_id,
            fields='id,name,size,mimeType,createdTime,modifiedTime,webViewLink'
        ).execute()
        
        logger.info(f"Retrieved file info: {result.get('name')}")
        
        return {
            'status': 'success',
            'file': result
        }
        
    except HttpError as e:
        logger.error(f"Google Drive API error: {e}")
        error_details = e.error_details[0] if e.error_details else {}
        
        if e.resp.status == 401:
            raise ValueError("Invalid or expired access token")
        elif e.resp.status == 404:
            raise ValueError(f"File not found: {file_id}")
        else:
            raise ValueError(f"Failed to get file info: {error_details.get('message', str(e))}")
            
    except Exception as e:
        logger.error(f"Unexpected error getting file info: {str(e)}")
        raise ValueError(f"Failed to get file info: {str(e)}")
