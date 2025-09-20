"""
File utilities for managing generated presentation files.
"""
import os
import uuid
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Configuration
SLIDES_DIR = "slides"
TEMP_DIR = "temp"
MAX_FILE_AGE_HOURS = 24


def ensure_directory_exists(directory_path: str) -> bool:
    """
    Ensure that a directory exists, create if it doesn't.
    
    Args:
        directory_path: Path to the directory
        
    Returns:
        True if directory exists or was created successfully
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {directory_path}: {str(e)}")
        return False


def generate_unique_filename(prefix: str = "presentation", extension: str = ".pptx") -> str:
    """
    Generate a unique filename with UUID.
    
    Args:
        prefix: Filename prefix
        extension: File extension
        
    Returns:
        Unique filename
    """
    unique_id = uuid.uuid4().hex[:8]
    return f"{prefix}_{unique_id}{extension}"


def get_file_path(filename: str, directory: str = SLIDES_DIR) -> str:
    """
    Get full file path for a filename in specified directory.
    
    Args:
        filename: Name of the file
        directory: Directory name
        
    Returns:
        Full file path
    """
    ensure_directory_exists(directory)
    return os.path.join(directory, filename)


def save_presentation(presentation, filename: Optional[str] = None) -> str:
    """
    Save a PowerPoint presentation to file.
    
    Args:
        presentation: python-pptx Presentation object
        filename: Optional custom filename
        
    Returns:
        Path to saved file
    """
    if not filename:
        filename = generate_unique_filename()
    
    filepath = get_file_path(filename)
    
    try:
        presentation.save(filepath)
        logger.info(f"Presentation saved successfully: {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Failed to save presentation: {str(e)}")
        raise


def get_download_url(filepath: str, base_url: str = "http://localhost:8000") -> str:
    """
    Generate download URL for a file.
    
    Args:
        filepath: Path to the file
        base_url: Base URL for the application
        
    Returns:
        Download URL
    """
    # Convert absolute path to relative path for URL
    if filepath.startswith(SLIDES_DIR):
        relative_path = filepath
    else:
        filename = os.path.basename(filepath)
        relative_path = f"{SLIDES_DIR}/{filename}"
    
    return f"{base_url}/{relative_path}"


def cleanup_old_files(directory: str = SLIDES_DIR, max_age_hours: int = MAX_FILE_AGE_HOURS) -> int:
    """
    Clean up old files from the specified directory.
    
    Args:
        directory: Directory to clean up
        max_age_hours: Maximum age of files in hours
        
    Returns:
        Number of files deleted
    """
    if not os.path.exists(directory):
        return 0
    
    import time
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    deleted_count = 0
    
    try:
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            
            if os.path.isfile(filepath):
                file_age = current_time - os.path.getmtime(filepath)
                
                if file_age > max_age_seconds:
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                        logger.info(f"Deleted old file: {filepath}")
                    except Exception as e:
                        logger.error(f"Failed to delete file {filepath}: {str(e)}")
    
    except Exception as e:
        logger.error(f"Error during cleanup: {str(e)}")
    
    logger.info(f"Cleanup completed: {deleted_count} files deleted")
    return deleted_count


def get_file_info(filepath: str) -> dict:
    """
    Get information about a file.
    
    Args:
        filepath: Path to the file
        
    Returns:
        Dictionary with file information
    """
    try:
        stat = os.stat(filepath)
        return {
            "filename": os.path.basename(filepath),
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created_time": stat.st_ctime,
            "modified_time": stat.st_mtime,
            "exists": True
        }
    except Exception as e:
        logger.error(f"Failed to get file info for {filepath}: {str(e)}")
        return {
            "filename": os.path.basename(filepath) if filepath else "unknown",
            "exists": False,
            "error": str(e)
        }


def validate_file_path(filepath: str) -> bool:
    """
    Validate that a file path is safe and exists.
    
    Args:
        filepath: Path to validate
        
    Returns:
        True if path is valid and safe
    """
    try:
        # Check if file exists
        if not os.path.exists(filepath):
            return False
        
        # Check if it's actually a file
        if not os.path.isfile(filepath):
            return False
        
        # Basic security check - ensure it's within allowed directories
        abs_path = os.path.abspath(filepath)
        current_dir = os.path.abspath(os.getcwd())
        
        if not abs_path.startswith(current_dir):
            logger.warning(f"File path outside allowed directory: {filepath}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Error validating file path {filepath}: {str(e)}")
        return False


def create_temp_file(content: bytes, extension: str = ".tmp") -> str:
    """
    Create a temporary file with given content.
    
    Args:
        content: Binary content to write
        extension: File extension
        
    Returns:
        Path to created temporary file
    """
    ensure_directory_exists(TEMP_DIR)
    filename = generate_unique_filename("temp", extension)
    filepath = get_file_path(filename, TEMP_DIR)
    
    try:
        with open(filepath, 'wb') as f:
            f.write(content)
        
        logger.info(f"Temporary file created: {filepath}")
        return filepath
        
    except Exception as e:
        logger.error(f"Failed to create temporary file: {str(e)}")
        raise


def get_file_extension(filename: str) -> str:
    """
    Get file extension from filename.
    
    Args:
        filename: Name of the file
        
    Returns:
        File extension including the dot
    """
    return Path(filename).suffix.lower()


def is_valid_presentation_file(filepath: str) -> bool:
    """
    Check if file is a valid PowerPoint presentation.
    
    Args:
        filepath: Path to the file
        
    Returns:
        True if file appears to be a valid PPTX file
    """
    try:
        if not validate_file_path(filepath):
            return False
        
        # Check extension
        if get_file_extension(filepath) != '.pptx':
            return False
        
        # Check file size (should be > 0 and < 100MB)
        file_info = get_file_info(filepath)
        if not file_info.get("exists", False):
            return False
        
        size_mb = file_info.get("size_mb", 0)
        if size_mb <= 0 or size_mb > 100:
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Error validating presentation file {filepath}: {str(e)}")
        return False


def get_available_disk_space(directory: str = ".") -> dict:
    """
    Get available disk space information.
    
    Args:
        directory: Directory to check
        
    Returns:
        Dictionary with disk space information
    """
    try:
        import shutil
        
        total, used, free = shutil.disk_usage(directory)
        
        return {
            "total_gb": round(total / (1024**3), 2),
            "used_gb": round(used / (1024**3), 2),
            "free_gb": round(free / (1024**3), 2),
            "free_percent": round((free / total) * 100, 1)
        }
        
    except Exception as e:
        logger.error(f"Error getting disk space info: {str(e)}")
        return {"error": str(e)}


# Initialize directories on import
ensure_directory_exists(SLIDES_DIR)
ensure_directory_exists(TEMP_DIR)
