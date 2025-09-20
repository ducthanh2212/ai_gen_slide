"""
PowerPoint presentation builder service.
Creates beautiful presentations with Gamma.app-inspired design.
"""
import logging
import asyncio
from typing import Dict, Any, List, Tuple, Union
from io import BytesIO
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from templates.themes import get_theme, apply_card_styling, apply_text_styling
from app.services.image_handler import fetch_multiple_images, validate_image_keywords

logger = logging.getLogger(__name__)


class PresentationBuilder:
    """Main class for building PowerPoint presentations."""
    
    def __init__(self, theme_name: str = "modern-blue"):
        self.theme = get_theme(theme_name)
        self.presentation = Presentation()
        self.presentation.slide_width = self.theme.slide_width
        self.presentation.slide_height = self.theme.slide_height
        
    def create_slide(self, layout_type: int = 6) -> Any:
        """Create a new slide with blank layout."""
        slide_layout = self.presentation.slide_layouts[layout_type]  # Blank layout
        return self.presentation.slides.add_slide(slide_layout)
    
    def apply_background_gradient(self, slide, start_color=None, end_color=None):
        """Apply solid background to slide (gradient disabled due to compatibility issues)."""
        try:
            background = slide.background
            fill = background.fill
            
            # Use theme colors if not specified
            if not start_color:
                start_color = getattr(self.theme, 'gradient_start', self.theme.primary_color)
            
            # Apply solid color instead of gradient
            fill.solid()
            fill.fore_color.rgb = start_color
            logger.debug(f"✅ Applied solid background color")
            
        except Exception as e:
            logger.debug(f"⚠️ Background application failed: {e}")
    
    def add_rounded_rectangle(self, slide, left, top, width, height):
        """Add a rounded rectangle shape to slide."""
        try:
            # Add rectangle shape
            shape = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                left, top, width, height
            )
            
            # Apply card styling
            apply_card_styling(shape, self.theme)
            
            return shape
            
        except Exception as e:
            logger.error(f"Error adding rounded rectangle: {e}")
            # Fallback: add basic rectangle
            return slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    
    def add_text_box(self, slide, left, top, width, height, text, style_type="body"):
        """Add a text box with specified styling."""
        try:
            # Add text box
            text_box = slide.shapes.add_textbox(left, top, width, height)
            text_frame = text_box.text_frame
            
            # Clear existing text
            text_frame.clear()
            
            # Add text
            p = text_frame.paragraphs[0]
            p.text = text
            
            # Apply text styling - pass text_frame, not paragraph
            apply_text_styling(text_frame, self.theme, style_type)
            
            # Configure text frame
            text_frame.word_wrap = True
            text_frame.auto_size = None
            
            return text_box
            
        except Exception as e:
            logger.error(f"Error adding text box: {e}")
            return None
    
    def add_image_to_slide(self, slide, image_data, left, top, width, height):
        """Add image to slide with error handling."""
        try:
            if not image_data:
                return None
            
            # Create image stream
            image_stream = BytesIO(image_data)
            
            # Add image to slide
            pic = slide.shapes.add_picture(image_stream, left, top, width, height)
            
            logger.debug(f"✅ Added image to slide")
            return pic
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to add image: {e}")
            return None
    
    def calculate_grid_layout(self, num_cards: int, available_width, available_height):
        """Calculate optimal grid layout for cards."""
        if num_cards <= 0:
            return []
        
        # Determine grid dimensions
        if num_cards == 1:
            cols, rows = 1, 1
        elif num_cards <= 2:
            cols, rows = 2, 1
        elif num_cards <= 4:
            cols, rows = 2, 2
        elif num_cards <= 6:
            cols, rows = 3, 2
        else:
            cols, rows = 3, 3
        
        # Calculate card dimensions
        spacing = self.theme.card_spacing
        card_width = (available_width - (cols - 1) * spacing) / cols
        card_height = (available_height - (rows - 1) * spacing) / rows
        
        # Generate positions
        positions = []
        for i in range(min(num_cards, cols * rows)):
            row = i // cols
            col = i % cols
            
            left = col * (card_width + spacing)
            top = row * (card_height + spacing)
            
            positions.append((left, top, card_width, card_height))
        
        return positions
    
    def build_hero_slide(self, slide, slide_data: Dict[str, Any], images: Dict[str, bytes]):
        """Build a hero layout slide."""
        slide_width = self.theme.slide_width
        slide_height = self.theme.slide_height
        margin = self.theme.margin
        
        # Apply background
        self.apply_background_gradient(slide)
        
        # Title area (top)
        title_height = Inches(1.5)
        title_box = self.add_text_box(
            slide, margin, margin, 
            slide_width - 2 * margin, title_height,
            slide_data["title"], "title"
        )
        
        # Subtitle if available
        content_top = margin + title_height + Inches(0.2)
        if slide_data.get("subtitle"):
            subtitle_height = Inches(0.8)
            subtitle_box = self.add_text_box(
                slide, margin, content_top,
                slide_width - 2 * margin, subtitle_height,
                slide_data["subtitle"], "subtitle"
            )
            content_top += subtitle_height + Inches(0.2)
        
        # Content area - split between image and text
        content_height = slide_height - content_top - margin
        content_width = slide_width - 2 * margin
        
        # Image on left (50%), content on right (50%)
        image_width = content_width * 0.48
        text_width = content_width * 0.48
        spacing = content_width * 0.04
        
        # Add image if available
        cards = slide_data.get("cards", [])
        if cards and images:
            card = cards[0]
            keywords = validate_image_keywords(card.get("image_keywords", ""))
            if keywords in images:
                self.add_image_to_slide(
                    slide, images[keywords],
                    margin, content_top,
                    image_width, content_height
                )
        
        # Add text content on the right
        text_left = margin + image_width + spacing
        if cards:
            card = cards[0]
            
            # Card title
            card_title_height = Inches(0.6)
            self.add_text_box(
                slide, text_left, content_top,
                text_width, card_title_height,
                card["title"], "subtitle"
            )
            
            # Bullet points
            bullet_top = content_top + card_title_height + Inches(0.2)
            bullet_height = content_height - card_title_height - Inches(0.2)
            
            bullet_text = "\n".join(f"• {point}" for point in card.get("bullet_points", []))
            if bullet_text:
                self.add_text_box(
                    slide, text_left, bullet_top,
                    text_width, bullet_height,
                    bullet_text, "body"
                )
    
    def build_grid_slide(self, slide, slide_data: Dict[str, Any], images: Dict[str, bytes]):
        """Build a grid layout slide."""
        slide_width = self.theme.slide_width
        slide_height = self.theme.slide_height
        margin = self.theme.margin
        
        # Apply background
        self.apply_background_gradient(slide)
        
        # Title area
        title_height = Inches(1.2)
        title_box = self.add_text_box(
            slide, margin, margin,
            slide_width - 2 * margin, title_height,
            slide_data["title"], "title"
        )
        
        # Grid area
        grid_top = margin + title_height + Inches(0.3)
        grid_height = slide_height - grid_top - margin
        grid_width = slide_width - 2 * margin
        
        cards = slide_data.get("cards", [])
        if not cards:
            return
        
        # Calculate grid positions
        positions = self.calculate_grid_layout(len(cards), grid_width, grid_height)
        
        # Create cards
        for i, (card, (left, top, width, height)) in enumerate(zip(cards, positions)):
            card_left = margin + left
            card_top = grid_top + top
            
            # Card background
            card_shape = self.add_rounded_rectangle(
                slide, card_left, card_top, width, height
            )
            
            # Card content layout - ensure everything fits inside card
            content_padding = self.theme.content_padding
            # Ensure padding doesn't exceed card size
            max_padding = min(content_padding, width * 0.1, height * 0.1)
            
            content_left = card_left + max_padding
            content_top = card_top + max_padding
            content_width = width - 2 * max_padding
            content_height = height - 2 * max_padding
            
            # Ensure minimum content area
            if content_width <= 0 or content_height <= 0:
                continue  # Skip this card if too small
            
            # Icon and title area (top 40% - but ensure minimum heights)
            header_height = max(Inches(0.5), content_height * 0.4)
            if header_height >= content_height * 0.8:  # If header too big, reduce it
                header_height = content_height * 0.6
            
            # Add icon if available - use text instead of emoji
            icon = card.get("icon")
            if icon and icon not in ["🎯", "💡", "⚠️", "🔧", "📈", "🌱"]:  # Skip problematic emojis
                icon_size = min(Inches(0.3), header_height * 0.5, content_width * 0.2)
                # Use colored bullet instead of emoji
                icon_text = "●"  # Use simple bullet
                icon_box = self.add_text_box(
                    slide, content_left, content_top,
                    icon_size, icon_size, icon_text, "body"
                )
                title_left = content_left + icon_size + Inches(0.05)
                title_width = content_width - icon_size - Inches(0.05)
            else:
                title_left = content_left
                title_width = content_width
            
            # Ensure title width is positive
            if title_width <= 0:
                title_left = content_left
                title_width = content_width
            
            # Card title - constrain to header area
            title_box = self.add_text_box(
                slide, title_left, content_top,
                title_width, header_height,
                card["title"], "subtitle"
            )
            
            # Bullet points (remaining space with spacing)
            bullet_top = content_top + header_height + Inches(0.05)  # Small gap
            bullet_height = content_height - header_height - Inches(0.05)
            
            # Ensure bullet area is positive
            if bullet_height > Inches(0.2):  # Only add bullets if enough space
                bullet_points = card.get("bullet_points", [])
                if bullet_points:
                    # Limit bullet points to avoid overflow - safe conversion
                    try:
                        height_in_inches = float(bullet_height / Inches(1))  # Convert to inches safely
                        max_points = min(3, max(1, int(height_in_inches * 2)))  # Estimate based on height
                    except:
                        max_points = 2  # Fallback to 2 points
                    
                    limited_points = bullet_points[:max_points]
                    bullet_text = "\n".join(f"• {point}" for point in limited_points)  # Single line spacing
                    bullet_box = self.add_text_box(
                        slide, content_left, bullet_top,
                        content_width, bullet_height,
                        bullet_text, "body"
                    )
            
            # Add small image if space allows and image available
            keywords = validate_image_keywords(card.get("image_keywords", ""))
            if keywords in images and content_width > Inches(2) and content_height > Inches(1.5):
                img_size = min(Inches(0.8), content_width * 0.3)
                img_left = card_left + width - img_size - content_padding
                img_top = card_top + content_padding
                
                self.add_image_to_slide(
                    slide, images[keywords],
                    img_left, img_top, img_size, img_size
                )
    
    def build_process_slide(self, slide, slide_data: Dict[str, Any], images: Dict[str, bytes]):
        """Build a process/timeline layout slide."""
        slide_width = self.theme.slide_width
        slide_height = self.theme.slide_height
        margin = self.theme.margin
        
        # Apply background
        self.apply_background_gradient(slide)
        
        # Title area
        title_height = Inches(1.2)
        title_box = self.add_text_box(
            slide, margin, margin,
            slide_width - 2 * margin, title_height,
            slide_data["title"], "title"
        )
        
        # Process area
        process_top = margin + title_height + Inches(0.3)
        process_height = slide_height - process_top - margin
        process_width = slide_width - 2 * margin
        
        cards = slide_data.get("cards", [])
        if not cards:
            return
        
        # Horizontal process flow
        card_width = (process_width - (len(cards) - 1) * self.theme.card_spacing) / len(cards)
        card_height = process_height * 0.8
        
        for i, card in enumerate(cards):
            card_left = margin + i * (card_width + self.theme.card_spacing)
            card_top = process_top + (process_height - card_height) / 2
            
            # Card background
            card_shape = self.add_rounded_rectangle(
                slide, card_left, card_top, card_width, card_height
            )
            
            # Step number
            step_size = Inches(0.4)
            step_box = self.add_text_box(
                slide, card_left + Inches(0.1), card_top + Inches(0.1),
                step_size, step_size, str(i + 1), "caption"
            )
            
            # Card content
            content_padding = self.theme.content_padding
            content_left = card_left + content_padding
            content_top = card_top + step_size + Inches(0.2)
            content_width = card_width - 2 * content_padding
            content_height = card_height - step_size - Inches(0.3) - content_padding
            
            # Card title
            title_height = content_height * 0.3
            title_box = self.add_text_box(
                slide, content_left, content_top,
                content_width, title_height,
                card["title"], "subtitle"
            )
            
            # Bullet points
            bullet_top = content_top + title_height
            bullet_height = content_height - title_height
            
            bullet_points = card.get("bullet_points", [])
            if bullet_points:
                bullet_text = "\n".join(f"• {point}" for point in bullet_points)
                bullet_box = self.add_text_box(
                    slide, content_left, bullet_top,
                    content_width, bullet_height,
                    bullet_text, "body"
                )
            
            # Add connecting arrow (except for last card)
            if i < len(cards) - 1:
                arrow_left = card_left + card_width + self.theme.card_spacing / 4
                arrow_top = card_top + card_height / 2 - Inches(0.1)
                arrow_width = self.theme.card_spacing / 2
                arrow_height = Inches(0.2)
                
                arrow_box = self.add_text_box(
                    slide, arrow_left, arrow_top,
                    arrow_width, arrow_height, "→", "body"
                )
    
    def build_title_slide(self, slide, slide_data: Dict[str, Any], images: Dict[str, bytes]):
        """Build a title-only slide."""
        slide_width = self.theme.slide_width
        slide_height = self.theme.slide_height
        margin = self.theme.margin
        
        # Apply background
        self.apply_background_gradient(slide)
        
        # Centered title
        title_height = Inches(2)
        title_top = (slide_height - title_height) / 2
        
        title_box = self.add_text_box(
            slide, margin, title_top,
            slide_width - 2 * margin, title_height,
            slide_data["title"], "title"
        )
        
        # Center align the title
        if title_box:
            for paragraph in title_box.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.CENTER
        
        # Subtitle if available
        if slide_data.get("subtitle"):
            subtitle_height = Inches(1)
            subtitle_top = title_top + title_height + Inches(0.3)
            
            subtitle_box = self.add_text_box(
                slide, margin, subtitle_top,
                slide_width - 2 * margin, subtitle_height,
                slide_data["subtitle"], "subtitle"
            )
            
            if subtitle_box:
                for paragraph in subtitle_box.text_frame.paragraphs:
                    paragraph.alignment = PP_ALIGN.CENTER


async def build_pptx(outline: Dict[str, Any], theme: str = "modern-blue", return_stream: bool = True, save_to_file: bool = False) -> Union[str, BytesIO]:
    """
    Main function to build PowerPoint presentation from outline.
    
    Args:
        outline: Validated presentation outline
        theme: Theme name
        return_stream: If True, return BytesIO stream (default for new behavior)
        save_to_file: If True, also save to file and return file path
        
    Returns:
        BytesIO stream if return_stream=True (default), File path if save_to_file=True
    """
    logger.info(f"Building presentation with theme: {theme}")
    
    # Create presentation builder
    builder = PresentationBuilder(theme)
    
    # Fetch images in parallel for all slides
    all_keywords = set()
    for slide_data in outline.get("slides", []):
        for card in slide_data.get("cards", []):
            keywords = validate_image_keywords(card.get("image_keywords", ""))
            if keywords:
                all_keywords.add(keywords)
    
    logger.info(f"Fetching images for keywords: {list(all_keywords)}")
    images = await fetch_multiple_images(list(all_keywords))
    logger.info(f"Successfully fetched {len(images)} images")
    
    # Build slides
    slides_data = outline.get("slides", [])
    for i, slide_data in enumerate(slides_data):
        logger.info(f"Building slide {i + 1}/{len(slides_data)}: {slide_data.get('title', 'Untitled')}")
        
        # Create slide
        slide = builder.create_slide()
        
        # Get layout type
        layout = slide_data.get("layout", "grid").lower()
        
        try:
            if layout == "hero":
                builder.build_hero_slide(slide, slide_data, images)
            elif layout == "grid":
                builder.build_grid_slide(slide, slide_data, images)
            elif layout == "process":
                builder.build_process_slide(slide, slide_data, images)
            elif layout == "title_only":
                builder.build_title_slide(slide, slide_data, images)
            else:
                # Default to grid layout
                builder.build_grid_slide(slide, slide_data, images)
                
        except Exception as e:
            logger.error(f"Error building slide {i + 1}: {str(e)}")
            # Create a simple fallback slide
            builder.add_text_box(
                slide, builder.theme.margin, builder.theme.margin,
                builder.theme.slide_width - 2 * builder.theme.margin,
                Inches(1),
                slide_data.get("title", "Slide Title"), "title"
            )
    
    # Generate filename
    import uuid
    import os
    
    filename = f"presentation_{uuid.uuid4().hex[:8]}.pptx"
    
    # Always create BytesIO stream first
    stream = BytesIO()
    builder.presentation.save(stream)
    stream.seek(0)
    logger.info(f"Presentation created in memory stream")
    
    if save_to_file:
        # Also save to file if requested
        slides_dir = "slides"
        
        # Ensure slides directory exists
        os.makedirs(slides_dir, exist_ok=True)
        
        filepath = os.path.join(slides_dir, filename)
        # Save from the stream to file
        stream.seek(0)
        with open(filepath, 'wb') as f:
            f.write(stream.read())
        
        logger.info(f"Presentation also saved to file: {filepath}")
        stream.seek(0)  # Reset stream position
        return filepath
    
    return stream
