"""
Theme definitions for presentation templates.
Inspired by Gamma.app's clean, modern design principles.
"""
import logging
from pptx.util import Pt, Inches
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

logger = logging.getLogger(__name__)


class BaseTheme:
    """Base theme class with common properties."""
    
    def __init__(self):
        self.slide_width = Inches(13.33)  # 16:9 aspect ratio
        self.slide_height = Inches(7.5)
        self.margin = Inches(0.5)
        self.card_radius = Pt(12)
        self.shadow_enabled = False  # Disable shadow to avoid compatibility issues
        
    def get_gradient_fill(self, shape, start_color, end_color):
        """Apply gradient fill to a shape."""
        try:
            fill = shape.fill
            fill.gradient()
            # Access gradient object after calling gradient()
            gradient = fill.gradient
            if hasattr(gradient, 'gradient_stops') and len(gradient.gradient_stops) >= 2:
                gradient.gradient_stops[0].color.rgb = start_color
                gradient.gradient_stops[1].color.rgb = end_color
            else:
                # Fallback to solid color if gradient fails
                fill.solid()
                fill.fore_color.rgb = start_color
        except Exception as e:
            # Fallback to solid color
            fill.solid()
            fill.fore_color.rgb = start_color


class ModernBlueTheme(BaseTheme):
    """Modern blue theme - clean and professional."""
    
    def __init__(self):
        super().__init__()
        self.name = "modern-blue"
        
        # Color palette
        self.primary_color = RGBColor(0, 123, 255)        # #007BFF
        self.secondary_color = RGBColor(108, 117, 125)     # #6C757D
        self.accent_color = RGBColor(23, 162, 184)         # #17A2B8
        self.background_color = RGBColor(248, 249, 250)    # #F8F9FA
        self.card_background = RGBColor(255, 255, 255)     # #FFFFFF
        self.text_color = RGBColor(33, 37, 41)             # #212529
        self.text_light = RGBColor(108, 117, 125)          # #6C757D
        
        # Gradient colors
        self.gradient_start = RGBColor(227, 242, 253)      # Light blue
        self.gradient_end = RGBColor(255, 255, 255)        # White
        
        # Typography
        self.title_font = "Segoe UI"
        self.body_font = "Segoe UI"
        self.title_size = Pt(36)
        self.subtitle_size = Pt(24)
        self.body_size = Pt(18)
        self.caption_size = Pt(14)
        
        # Layout dimensions - optimized spacing
        self.card_spacing = Inches(0.3)  # Reduced from 0.4
        self.content_padding = Inches(0.2)  # Reduced from 0.4 to fit more content


class ElegantGrayTheme(BaseTheme):
    """Elegant gray theme - sophisticated and minimal."""
    
    def __init__(self):
        super().__init__()
        self.name = "elegant-gray"
        
        # Color palette
        self.primary_color = RGBColor(52, 58, 64)          # #343A40
        self.secondary_color = RGBColor(134, 142, 150)     # #868E96
        self.accent_color = RGBColor(220, 53, 69)          # #DC3545
        self.background_color = RGBColor(255, 255, 255)    # #FFFFFF
        self.card_background = RGBColor(248, 249, 250)     # #F8F9FA
        self.text_color = RGBColor(33, 37, 41)             # #212529
        self.text_light = RGBColor(134, 142, 150)          # #868E96
        
        # Gradient colors
        self.gradient_start = RGBColor(233, 236, 239)      # Light gray
        self.gradient_end = RGBColor(255, 255, 255)        # White
        
        # Typography
        self.title_font = "Calibri"
        self.body_font = "Calibri"
        self.title_size = Pt(32)
        self.subtitle_size = Pt(22)
        self.body_size = Pt(16)
        self.caption_size = Pt(12)
        
        # Layout dimensions
        self.card_spacing = Inches(0.15)
        self.content_padding = Inches(0.25)


class VibrantGreenTheme(BaseTheme):
    """Vibrant green theme - fresh and energetic."""
    
    def __init__(self):
        super().__init__()
        self.name = "vibrant-green"
        
        # Color palette
        self.primary_color = RGBColor(40, 167, 69)         # #28A745
        self.secondary_color = RGBColor(108, 117, 125)     # #6C757D
        self.accent_color = RGBColor(255, 193, 7)          # #FFC107
        self.background_color = RGBColor(248, 255, 248)    # Light green tint
        self.card_background = RGBColor(255, 255, 255)     # #FFFFFF
        self.text_color = RGBColor(33, 37, 41)             # #212529
        self.text_light = RGBColor(108, 117, 125)          # #6C757D
        
        # Gradient colors
        self.gradient_start = RGBColor(212, 237, 218)      # Light green
        self.gradient_end = RGBColor(255, 255, 255)        # White
        
        # Typography
        self.title_font = "Arial"
        self.body_font = "Arial"
        self.title_size = Pt(34)
        self.subtitle_size = Pt(24)
        self.body_size = Pt(18)
        self.caption_size = Pt(14)
        
        # Layout dimensions
        self.card_spacing = Inches(0.25)
        self.content_padding = Inches(0.3)


class WarmOrangeTheme(BaseTheme):
    """Warm orange theme - creative and energetic."""
    
    def __init__(self):
        super().__init__()
        self.name = "warm-orange"
        
        # Color palette
        self.primary_color = RGBColor(253, 126, 20)        # #FD7E14
        self.secondary_color = RGBColor(108, 117, 125)     # #6C757D
        self.accent_color = RGBColor(220, 53, 69)          # #DC3545
        self.background_color = RGBColor(255, 252, 248)    # Warm white
        self.card_background = RGBColor(255, 255, 255)     # #FFFFFF
        self.text_color = RGBColor(33, 37, 41)             # #212529
        self.text_light = RGBColor(108, 117, 125)          # #6C757D
        
        # Gradient colors
        self.gradient_start = RGBColor(254, 236, 220)      # Light orange
        self.gradient_end = RGBColor(255, 255, 255)        # White
        
        # Typography
        self.title_font = "Segoe UI"
        self.body_font = "Segoe UI"
        self.title_size = Pt(36)
        self.subtitle_size = Pt(24)
        self.body_size = Pt(18)
        self.caption_size = Pt(14)
        
        # Layout dimensions
        self.card_spacing = Inches(0.2)
        self.content_padding = Inches(0.3)


class DeepPurpleTheme(BaseTheme):
    """Deep purple theme - luxury and sophistication."""
    
    def __init__(self):
        super().__init__()
        self.name = "deep-purple"
        
        # Color palette
        self.primary_color = RGBColor(102, 16, 242)        # #6610F2
        self.secondary_color = RGBColor(108, 117, 125)     # #6C757D
        self.accent_color = RGBColor(253, 126, 20)         # #FD7E14
        self.background_color = RGBColor(252, 250, 255)    # Light purple tint
        self.card_background = RGBColor(255, 255, 255)     # #FFFFFF
        self.text_color = RGBColor(33, 37, 41)             # #212529
        self.text_light = RGBColor(108, 117, 125)          # #6C757D
        
        # Gradient colors
        self.gradient_start = RGBColor(237, 230, 254)      # Light purple
        self.gradient_end = RGBColor(255, 255, 255)        # White
        
        # Typography
        self.title_font = "Calibri"
        self.body_font = "Calibri"
        self.title_size = Pt(32)
        self.subtitle_size = Pt(22)
        self.body_size = Pt(16)
        self.caption_size = Pt(12)
        
        # Layout dimensions
        self.card_spacing = Inches(0.18)
        self.content_padding = Inches(0.25)


# Theme registry
THEMES = {
    "modern-blue": ModernBlueTheme,
    "elegant-gray": ElegantGrayTheme,
    "vibrant-green": VibrantGreenTheme,
    "warm-orange": WarmOrangeTheme,
    "deep-purple": DeepPurpleTheme,
}


def get_theme(theme_name: str) -> BaseTheme:
    """
    Get a theme instance by name.
    
    Args:
        theme_name: Name of the theme
        
    Returns:
        Theme instance
    """
    theme_class = THEMES.get(theme_name, ModernBlueTheme)
    return theme_class()


def get_available_themes() -> list:
    """Get list of available theme names."""
    return list(THEMES.keys())


def apply_card_styling(shape, theme: BaseTheme):
    """
    Apply Gamma.app-style card styling to a shape.
    
    Args:
        shape: PowerPoint shape object
        theme: Theme instance
    """
    # Set fill color
    shape.fill.solid()
    shape.fill.fore_color.rgb = theme.card_background
    
    # Set border
    line = shape.line
    line.color.rgb = theme.secondary_color
    line.width = Pt(0.5)
    
    # Add shadow if supported (simplified version)
    if hasattr(shape, 'shadow') and theme.shadow_enabled:
        try:
            shadow = shape.shadow
            shadow.visible = True
            # Only set basic shadow properties to avoid compatibility issues
        except Exception as e:
            # Shadow formatting not supported in this version
            logger.debug(f"Shadow formatting not available: {e}")
            pass


def apply_text_styling(text_frame, theme: BaseTheme, style_type: str = "body"):
    """
    Apply text styling based on theme and style type.
    
    Args:
        text_frame: PowerPoint text frame
        theme: Theme instance
        style_type: "title", "subtitle", "body", or "caption"
    """
    paragraph = text_frame.paragraphs[0]
    
    # Set font and size
    if style_type == "title":
        paragraph.font.name = theme.title_font
        paragraph.font.size = theme.title_size
        paragraph.font.color.rgb = theme.text_color
        paragraph.font.bold = True
        paragraph.alignment = PP_ALIGN.LEFT
    elif style_type == "subtitle":
        paragraph.font.name = theme.body_font
        paragraph.font.size = theme.subtitle_size
        paragraph.font.color.rgb = theme.text_light
        paragraph.alignment = PP_ALIGN.LEFT
    elif style_type == "body":
        paragraph.font.name = theme.body_font
        paragraph.font.size = theme.body_size
        paragraph.font.color.rgb = theme.text_color
        paragraph.alignment = PP_ALIGN.LEFT
    elif style_type == "caption":
        paragraph.font.name = theme.body_font
        paragraph.font.size = theme.caption_size
        paragraph.font.color.rgb = theme.text_light
        paragraph.alignment = PP_ALIGN.LEFT
    
    # Set text anchor
    text_frame.vertical_anchor = MSO_ANCHOR.TOP
    text_frame.margin_left = Inches(0.1)
    text_frame.margin_right = Inches(0.1)
    text_frame.margin_top = Inches(0.05)
    text_frame.margin_bottom = Inches(0.05)
    text_frame.word_wrap = True
