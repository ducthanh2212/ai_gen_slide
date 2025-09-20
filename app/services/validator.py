"""
Validation service for presentation outline and content.
"""
import logging
from typing import Dict, Any, List
from app.schemas import PresentationOutline, SlideOutline, SlideCard

logger = logging.getLogger(__name__)


def trim_text(text: str, max_length: int) -> str:
    """Trim text to maximum length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def validate_and_clean_cards(cards: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Validate and clean slide cards."""
    cleaned_cards = []
    
    for card in cards:
        if not isinstance(card, dict):
            continue
            
        # Ensure required fields
        if not card.get("title"):
            continue
            
        cleaned_card = {
            "title": trim_text(str(card["title"]).strip(), 100),
            "bullet_points": [],
            "image_keywords": str(card.get("image_keywords", "")).strip()[:100],
            "icon": str(card.get("icon", "")).strip() if card.get("icon") else None
        }
        
        # Clean bullet points
        bullet_points = card.get("bullet_points", [])
        if isinstance(bullet_points, list):
            for point in bullet_points[:5]:  # Max 5 bullet points
                if isinstance(point, str) and point.strip():
                    cleaned_point = trim_text(point.strip(), 50)
                    cleaned_card["bullet_points"].append(cleaned_point)
        
        cleaned_cards.append(cleaned_card)
    
    return cleaned_cards


def validate_slide(slide: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean a single slide."""
    if not isinstance(slide, dict):
        raise ValueError("Slide must be a dictionary")
    
    # Required fields
    if not slide.get("title"):
        raise ValueError("Slide title is required")
    
    layout = slide.get("layout", "grid")
    allowed_layouts = ["hero", "grid", "process", "title_only", "comparison", "timeline"]
    if layout not in allowed_layouts:
        logger.warning(f"Invalid layout '{layout}', defaulting to 'grid'")
        layout = "grid"
    
    cleaned_slide = {
        "title": trim_text(str(slide["title"]).strip(), 150),
        "layout": layout,
        "cards": [],
        "subtitle": None,
        "background_color": None
    }
    
    # Optional subtitle
    if slide.get("subtitle"):
        cleaned_slide["subtitle"] = trim_text(str(slide["subtitle"]).strip(), 200)
    
    # Optional background color
    if slide.get("background_color"):
        bg_color = str(slide["background_color"]).strip()
        if bg_color.startswith("#") and len(bg_color) in [4, 7]:
            cleaned_slide["background_color"] = bg_color
    
    # Validate cards
    cards = slide.get("cards", [])
    if isinstance(cards, list):
        cleaned_slide["cards"] = validate_and_clean_cards(cards)
    
    # Ensure layouts that need cards have them
    if layout in ["grid", "process"] and len(cleaned_slide["cards"]) == 0:
        logger.warning(f"Layout '{layout}' needs cards, adding default card")
        cleaned_slide["cards"] = [{
            "title": "Main Content",
            "bullet_points": ["Key point"],
            "image_keywords": "presentation business",
            "icon": None
        }]
    
    return cleaned_slide


def validate_outline(outline: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and clean the complete presentation outline.
    
    Args:
        outline: Raw outline dictionary from AI generation
        
    Returns:
        Cleaned and validated outline dictionary
        
    Raises:
        ValueError: If outline structure is invalid
    """
    if not isinstance(outline, dict):
        raise ValueError("Outline must be a dictionary")
    
    # Required fields
    if not outline.get("title"):
        raise ValueError("Presentation title is required")
    
    if not outline.get("slides") or not isinstance(outline["slides"], list):
        raise ValueError("Slides list is required")
    
    if len(outline["slides"]) == 0:
        raise ValueError("At least one slide is required")
    
    # Clean the outline
    cleaned_outline = {
        "title": trim_text(str(outline["title"]).strip(), 200),
        "theme": str(outline.get("theme", "modern-blue")).strip(),
        "slides": []
    }
    
    # Validate each slide
    for i, slide in enumerate(outline["slides"]):
        try:
            cleaned_slide = validate_slide(slide)
            cleaned_outline["slides"].append(cleaned_slide)
        except Exception as e:
            logger.error(f"Error validating slide {i + 1}: {str(e)}")
            # Skip invalid slides but continue processing
            continue
    
    if len(cleaned_outline["slides"]) == 0:
        raise ValueError("No valid slides found after validation")
    
    # Validate using Pydantic model for final check
    try:
        validated_outline = PresentationOutline(**cleaned_outline)
        return validated_outline.dict()
    except Exception as e:
        logger.error(f"Pydantic validation failed: {str(e)}")
        raise ValueError(f"Outline validation failed: {str(e)}")


def check_content_quality(outline: Dict[str, Any]) -> List[str]:
    """
    Check content quality and return warnings/suggestions.
    
    Args:
        outline: Validated outline dictionary
        
    Returns:
        List of warning messages
    """
    warnings = []
    
    slides = outline.get("slides", [])
    
    # Check slide count
    if len(slides) < 3:
        warnings.append("Presentation has fewer than 3 slides - consider adding more content")
    elif len(slides) > 15:
        warnings.append("Presentation has many slides - consider condensing content")
    
    # Check for variety in layouts
    layouts = [slide.get("layout") for slide in slides]
    unique_layouts = set(layouts)
    if len(unique_layouts) == 1:
        warnings.append("All slides use the same layout - consider varying layouts for visual interest")
    
    # Check for empty or sparse content
    for i, slide in enumerate(slides):
        slide_num = i + 1
        
        # Check title length
        title = slide.get("title", "")
        if len(title) < 3:
            warnings.append(f"Slide {slide_num} title is very short")
        
        # Check cards content
        cards = slide.get("cards", [])
        if slide.get("layout") in ["grid", "process"] and len(cards) == 0:
            warnings.append(f"Slide {slide_num} with {slide['layout']} layout has no cards")
        
        for j, card in enumerate(cards):
            card_num = j + 1
            bullet_points = card.get("bullet_points", [])
            if len(bullet_points) == 0:
                warnings.append(f"Slide {slide_num}, Card {card_num} has no bullet points")
            elif all(len(point) < 5 for point in bullet_points):
                warnings.append(f"Slide {slide_num}, Card {card_num} has very short bullet points")
    
    return warnings


def auto_fix_outline(outline: Dict[str, Any]) -> Dict[str, Any]:
    """
    Automatically fix common issues in the outline.
    
    Args:
        outline: Outline dictionary with potential issues
        
    Returns:
        Fixed outline dictionary
    """
    fixed_outline = outline.copy()
    slides = fixed_outline.get("slides", [])
    
    for slide in slides:
        layout = slide.get("layout")
        cards = slide.get("cards", [])
        
        # Fix missing cards for layouts that need them
        if layout in ["grid", "process"] and len(cards) == 0:
            slide["cards"] = [{
                "title": "Main Point",
                "bullet_points": ["Key information", "Supporting detail"],
                "image_keywords": "business presentation",
                "icon": "📋"
            }]
        
        # Fix too many cards
        elif len(cards) > 6:
            slide["cards"] = cards[:6]
        
        # Fix empty bullet points
        for card in slide.get("cards", []):
            if len(card.get("bullet_points", [])) == 0:
                card["bullet_points"] = ["Key point"]
            elif len(card["bullet_points"]) > 5:
                card["bullet_points"] = card["bullet_points"][:5]
    
    return fixed_outline
