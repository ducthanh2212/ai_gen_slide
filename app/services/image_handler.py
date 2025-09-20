"""
Image handling service for fetching and processing images from external APIs.
"""
import os
import logging
import aiohttp
import asyncio
from typing import Optional, Tuple
from io import BytesIO
from PIL import Image
import requests

logger = logging.getLogger(__name__)

# Note: Don't load API key here - it will be loaded dynamically
UNSPLASH_BASE_URL = "https://api.unsplash.com"


async def fetch_image_from_unsplash(keywords: str, width: int = 800, height: int = 600) -> Optional[bytes]:
    """
    Fetch an image from Unsplash based on keywords.
    
    Args:
        keywords: Search keywords for image
        width: Desired image width
        height: Desired image height
        
    Returns:
        Image bytes or None if failed
    """
    # Get API key dynamically
    unsplash_api_key = os.getenv("UNSPLASH_API_KEY")
    if not unsplash_api_key:
        logger.warning("🖼️ Unsplash API key not found")
        return None
    
    try:
        logger.info(f"🔍 Searching Unsplash for: '{keywords}'")
        async with aiohttp.ClientSession() as session:
            # Search for photos
            search_url = f"{UNSPLASH_BASE_URL}/search/photos"
            headers = {"Authorization": f"Client-ID {unsplash_api_key}"}
            params = {
                "query": keywords,
                "page": 1,
                "per_page": 10,
                "orientation": "landscape"
            }
            
            async with session.get(search_url, headers=headers, params=params) as response:
                if response.status != 200:
                    logger.error(f"❌ Unsplash search failed: {response.status}")
                    return None
                
                try:
                    data = await response.json()
                except Exception as json_error:
                    logger.error(f"❌ Failed to parse JSON response: {json_error}")
                    return None
                
                if not isinstance(data, dict):
                    logger.error(f"❌ Invalid response format from Unsplash")
                    return None
                    
                results = data.get("results")
                if not results or not isinstance(results, list) or len(results) == 0:
                    logger.warning(f"❌ No images found for keywords: {keywords}")
                    return None
                
                # Get the first image with thorough validation
                photo = results[0]
                if not isinstance(photo, dict):
                    logger.error(f"❌ Invalid photo data structure")
                    return None
                    
                urls = photo.get("urls")
                if not isinstance(urls, dict):
                    logger.error(f"❌ No valid URLs found in photo data")
                    return None
                    
                image_url = urls.get("regular")
                if not image_url or not isinstance(image_url, str):
                    logger.error(f"❌ No regular URL found in photo data")
                    return None
                
                # Safe description extraction
                description = "No description"
                if isinstance(photo.get('description'), str):
                    description = photo['description'][:50]
                elif isinstance(photo.get('alt_description'), str):
                    description = photo['alt_description'][:50]
                    
                logger.info(f"✅ Found image: {description}...")
                
                # Download the image
                async with session.get(image_url) as img_response:
                    if img_response.status == 200:
                        try:
                            image_data = await img_response.read()
                            if image_data and len(image_data) > 0:
                                logger.info(f"📸 Downloaded image: {len(image_data)} bytes")
                                return image_data
                            else:
                                logger.error(f"❌ Downloaded empty image data")
                                return None
                        except Exception as download_error:
                            logger.error(f"❌ Error reading image data: {download_error}")
                            return None
                    else:
                        logger.error(f"❌ Failed to download image: {img_response.status}")
                        return None
                    
    except Exception as e:
        logger.error(f"❌ Error fetching image from Unsplash: {str(e)}")
        return None


def create_placeholder_image(width: int, height: int, text: str = "Image") -> bytes:
    """
    Create a placeholder image with text.
    
    Args:
        width: Image width
        height: Image height
        text: Text to display on placeholder
        
    Returns:
        Image bytes
    """
    try:
        # Create a simple colored placeholder
        img = Image.new('RGB', (width, height), color='#E8F4F8')
        
        # Convert to bytes
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()
        
    except Exception as e:
        logger.error(f"Error creating placeholder image: {str(e)}")
        # Return a minimal 1x1 pixel image as final fallback
        img = Image.new('RGB', (1, 1), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()


def resize_and_crop_image(image_bytes: bytes, target_width: int, target_height: int) -> bytes:
    """
    Resize and crop image to fit target dimensions with cover-like behavior.
    
    Args:
        image_bytes: Original image bytes
        target_width: Target width
        target_height: Target height
        
    Returns:
        Processed image bytes
    """
    try:
        img = Image.open(BytesIO(image_bytes))
        
        # Convert to RGB if necessary
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Calculate aspect ratios
        img_ratio = img.width / img.height
        target_ratio = target_width / target_height
        
        if img_ratio > target_ratio:
            # Image is wider than target, crop width
            new_height = target_height
            new_width = int(new_height * img_ratio)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Center crop
            left = (new_width - target_width) // 2
            img = img.crop((left, 0, left + target_width, target_height))
        else:
            # Image is taller than target, crop height
            new_width = target_width
            new_height = int(new_width / img_ratio)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Center crop
            top = (new_height - target_height) // 2
            img = img.crop((0, top, target_width, top + target_height))
        
        # Convert back to bytes
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG', optimize=True, quality=85)
        return img_bytes.getvalue()
        
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        return create_placeholder_image(target_width, target_height)


async def fetch_and_process_image(keywords: str, width: int = 800, height: int = 600) -> bytes:
    """
    Main function to fetch and process an image.
    
    Args:
        keywords: Search keywords
        width: Target width
        height: Target height
        
    Returns:
        Processed image bytes
    """
    if not keywords.strip():
        logger.info("No keywords provided, using placeholder")
        return create_placeholder_image(width, height)
    
    # Try to fetch from Unsplash
    image_bytes = await fetch_image_from_unsplash(keywords, width, height)
    
    if image_bytes:
        # Process the image
        processed_bytes = resize_and_crop_image(image_bytes, width, height)
        logger.info(f"Successfully fetched and processed image for: {keywords}")
        return processed_bytes
    else:
        # Use placeholder
        logger.info(f"Using placeholder image for: {keywords}")
        return create_placeholder_image(width, height, f"📷 {keywords[:20]}")


async def fetch_multiple_images(keyword_list: list, width: int = 800, height: int = 600) -> dict:
    """
    Fetch multiple images concurrently.
    
    Args:
        keyword_list: List of keyword strings
        width: Target width
        height: Target height
        
    Returns:
        Dictionary mapping keywords to image bytes
    """
    logger.info(f"🖼️ FETCH_MULTIPLE_IMAGES CALLED with {len(keyword_list)} keywords")
    logger.info(f"🔍 Keywords: {keyword_list}")
    
    tasks = []
    for keywords in keyword_list:
        task = fetch_and_process_image(keywords, width, height)
        tasks.append((keywords, task))
    
    results = {}
    if tasks:
        # Execute tasks concurrently but limit to avoid rate limiting
        semaphore = asyncio.Semaphore(3)  # Max 3 concurrent requests
        
        async def fetch_with_semaphore(keywords, task):
            async with semaphore:
                return keywords, await task
        
        completed = await asyncio.gather(*[
            fetch_with_semaphore(keywords, task) 
            for keywords, task in tasks
        ])
        
        results = dict(completed)
    
    # Log success
    successful_fetches = len([r for r in results.values() if r is not None])
    logger.info(f"Successfully fetched {successful_fetches} images")
    
    return results


def validate_image_keywords(keywords: str) -> str:
    """
    Validate and clean image keywords.
    
    Args:
        keywords: Raw keywords string
        
    Returns:
        Cleaned keywords string
    """
    if not keywords:
        return "presentation business"
    
    # Clean up keywords
    cleaned = keywords.strip().lower()
    
    # Remove special characters and limit length
    cleaned = ''.join(c for c in cleaned if c.isalnum() or c.isspace())
    
    # Split and rejoin to remove extra spaces
    words = cleaned.split()
    cleaned = ' '.join(words[:5])  # Max 5 words
    
    if not cleaned:
        return "presentation business"
    
    return cleaned


# Cache for frequently used placeholder images
_placeholder_cache = {}


def get_cached_placeholder(width: int, height: int, color: str = "#E8F4F8") -> bytes:
    """Get a cached placeholder image or create one."""
    cache_key = f"{width}x{height}_{color}"
    
    if cache_key not in _placeholder_cache:
        _placeholder_cache[cache_key] = create_placeholder_image(width, height)
    
    return _placeholder_cache[cache_key]
