"""
Pydantic models for request/response validation and JSON schema definition.
"""
from typing import List, Dict, Optional, Any, Union
from pydantic import BaseModel, Field, validator, EmailStr


class PresentationInput(BaseModel):
    """Input schema for presentation generation request."""
    prompt: str = Field(..., min_length=10, max_length=500, description="Description of the presentation to generate")
    num_slides: int = Field(default=5, ge=2, le=20, description="Number of slides to generate")
    theme: str = Field(default="modern-blue", description="Theme name for the presentation")
    additional_info: Optional[str] = Field(default="", max_length=300, description="Additional information to guide content generation (e.g., target audience, tone, restrictions)")
    
    @validator('prompt')
    def validate_prompt(cls, v):
        if not v.strip():
            raise ValueError('Prompt cannot be empty')
        return v.strip()
    
    @validator('additional_info')
    def validate_additional_info(cls, v):
        if v is None:
            return ""
        return v.strip()


class SlideCard(BaseModel):
    """Schema for individual slide cards."""
    title: str = Field(..., max_length=100, description="Card title")
    bullet_points: List[str] = Field(default_factory=list, description="List of bullet points")
    image_keywords: str = Field(default="", max_length=100, description="Keywords for image search")
    icon: Optional[str] = Field(default=None, description="Unicode icon or icon name")
    
    @validator('bullet_points')
    def validate_bullet_points(cls, v):
        # Ensure each bullet point is not too long
        return [point[:50] + "..." if len(point) > 50 else point for point in v]


class TextStyle(BaseModel):
    """Text styling configuration."""
    font_size: int = Field(default=18, ge=10, le=72)
    color: str = Field(default="#000000", description="Hex color code")
    font_family: str = Field(default="Arial", description="Font family name")
    bold: bool = Field(default=False)
    italic: bool = Field(default=False)


class SlideOutline(BaseModel):
    """Schema for individual slide structure."""
    title: str = Field(..., max_length=150, description="Slide title")
    layout: str = Field(..., description="Layout type: hero, grid, process, title_only")
    cards: List[SlideCard] = Field(default_factory=list, description="Cards for grid/process layouts")
    background_color: Optional[str] = Field(default=None, description="Hex color for background")
    title_style: Optional[TextStyle] = Field(default=None, description="Title text styling")
    subtitle: Optional[str] = Field(default=None, max_length=200, description="Optional subtitle")
    
    @validator('layout')
    def validate_layout(cls, v):
        allowed_layouts = ['hero', 'grid', 'process', 'title_only', 'comparison', 'timeline']
        if v not in allowed_layouts:
            raise ValueError(f'Layout must be one of: {allowed_layouts}')
        return v


class PresentationOutline(BaseModel):
    """Complete presentation outline schema."""
    title: str = Field(..., max_length=200, description="Presentation title")
    slides: List[SlideOutline] = Field(..., min_items=1, max_items=20, description="List of slides")
    theme: str = Field(default="modern-blue", description="Theme name")
    
    @validator('slides')
    def validate_slides_content(cls, v):
        for slide in v:
            # Ensure grid/process layouts have cards
            if slide.layout in ['grid', 'process'] and len(slide.cards) == 0:
                raise ValueError(f'Layout "{slide.layout}" requires at least one card')
        return v


class PresentationResponse(BaseModel):
    """Response schema for successful presentation generation."""
    status: str = Field(default="success")
    download_url: str = Field(..., description="URL to download the generated PPTX file")
    filename: str = Field(..., description="Generated filename")
    slides_count: int = Field(..., description="Number of slides generated")
    theme: str = Field(..., description="Theme used")
    presentation_id: Optional[str] = Field(default=None, description="Unique ID for the presentation (for Google Drive upload)")


class PreviewResponse(BaseModel):
    """Response schema for presentation preview with JSON outline."""
    status: str = Field(default="success")
    outline: PresentationOutline = Field(..., description="Complete presentation outline for FE rendering")
    presentation_id: str = Field(..., description="Unique ID for the presentation")


class RefreshTTLInput(BaseModel):
    """Input schema for TTL refresh request."""
    presentation_id: str = Field(..., description="Unique presentation ID")


class RefreshTTLResponse(BaseModel):
    """Response schema for TTL refresh."""
    status: str = Field(default="success")
    message: str = Field(default="TTL refreshed", description="Success message")


class ErrorResponse(BaseModel):
    """Error response schema."""
    status: str = Field(default="error")
    message: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(default=None, description="Specific error code")


class UserOutlineInput(BaseModel):
    """Input schema for user-provided outline processing."""
    outline: Union[str, dict] = Field(..., description="User outline as text or JSON dict")
    num_slides: int = Field(..., ge=1, le=20, description="Exact number of slides to generate")
    theme: str = Field(default="modern-blue", description="Theme name for the presentation")
    additional_info: Optional[str] = Field(default="", max_length=300, description="Additional information to guide content generation (e.g., target audience, tone, restrictions)")
    
    @validator('outline')
    def validate_outline(cls, v):
        if isinstance(v, str):
            if not v.strip():
                raise ValueError('Outline text cannot be empty')
            return v.strip()
        elif isinstance(v, dict):
            if not v:
                raise ValueError('Outline dict cannot be empty')
            return v
        else:
            raise ValueError('Outline must be either string or dict')
    
    @validator('additional_info')
    def validate_additional_info(cls, v):
        if v is None:
            return ""
        return v.strip()


# Sample data for testing
SAMPLE_OUTLINE = {
    "title": "Mẹo Tiết Kiệm Điện Năng",
    "theme": "modern-blue",
    "slides": [
        {
            "title": "Giới Thiệu Về Tiết Kiệm Điện",
            "layout": "hero",
            "subtitle": "Tại sao chúng ta cần tiết kiệm điện năng?",
            "cards": [
                {
                    "title": "Tầm Quan Trọng",
                    "bullet_points": ["Giảm chi phí sinh hoạt", "Bảo vệ môi trường", "Tiết kiệm tài nguyên"],
                    "image_keywords": "energy saving environment"
                }
            ]
        },
        {
            "title": "Lợi Ích Của Việc Tiết Kiệm Điện",
            "layout": "grid",
            "cards": [
                {
                    "title": "Giảm Chi Phí",
                    "bullet_points": ["Hóa đơn điện thấp hơn", "Tiết kiệm cho gia đình"],
                    "image_keywords": "money saving bills",
                    "icon": "💰"
                },
                {
                    "title": "Bảo Vệ Môi Trường",
                    "bullet_points": ["Giảm phát thải CO2", "Bảo vệ tài nguyên thiên nhiên"],
                    "image_keywords": "green environment nature",
                    "icon": "🌱"
                },
                {
                    "title": "Nâng Cao Ý Thức",
                    "bullet_points": ["Giáo dục thế hệ trẻ", "Thói quen sống xanh"],
                    "image_keywords": "education awareness",
                    "icon": "🧠"
                }
            ]
        },
        {
            "title": "Các Biện Pháp Tiết Kiệm",
            "layout": "process",
            "cards": [
                {
                    "title": "Sử dụng đèn LED",
                    "bullet_points": ["Tiêu thụ ít điện hơn", "Tuổi thọ cao"],
                    "image_keywords": "LED light bulb"
                },
                {
                    "title": "Tắt thiết bị không dùng",
                    "bullet_points": ["Rút phích cắm", "Tắt chế độ chờ"],
                    "image_keywords": "power switch off"
                },
                {
                    "title": "Sử dụng thiết bị tiết kiệm",
                    "bullet_points": ["Máy điều hòa inverter", "Tủ lạnh tiết kiệm"],
                    "image_keywords": "energy efficient appliances"
                }
            ]
        }
    ]
}


class GoogleLoginResponse(BaseModel):
    """Response schema for Google login initiation."""
    redirect_url: str = Field(..., description="URL to redirect user for Google OAuth")
    state: str = Field(..., description="State parameter for OAuth security")


class GoogleCallbackResponse(BaseModel):
    """Response schema for Google OAuth callback."""
    access_token: str = Field(..., description="Google access token")
    user_email: str = Field(..., description="User's email address")
    user_name: str = Field(..., description="User's display name")
    expires_in: int = Field(..., description="Token expiration time in seconds")


class UploadToDriveInput(BaseModel):
    """Input schema for uploading PPTX to Google Drive."""
    presentation_id: str = Field(..., description="ID of previously generated presentation")
    access_token: str = Field(..., description="Google access token")
    folder_id: Optional[str] = Field(default=None, description="Google Drive folder ID (optional)")
    file_name: Optional[str] = Field(default="presentation.pptx", description="Name for the uploaded file")
    
    @validator('file_name')
    def validate_file_name(cls, v):
        if not v.endswith('.pptx'):
            v += '.pptx'
        return v


class UploadToDriveResponse(BaseModel):
    """Response schema for Google Drive upload."""
    status: str = Field(..., description="Upload status")
    drive_link: str = Field(..., description="Google Drive link to uploaded file")
    file_id: str = Field(..., description="Google Drive file ID")
    file_name: str = Field(..., description="Name of uploaded file")


class ExportInput(BaseModel):
    """Input schema for exporting PPTX bytes to Google Drive."""
    pptx_bytes: str = Field(..., description="Base64 encoded PPTX bytes")
    folder_id: Optional[str] = Field(default=None, description="Google Drive folder ID (optional)")
    access_token: str = Field(..., description="Google access token")
    file_name: Optional[str] = Field(default="presentation.pptx", description="Name for the uploaded file")
    
    @validator('file_name')
    def validate_file_name(cls, v):
        if not v.endswith('.pptx'):
            v += '.pptx'
        return v


# Draft Management Schemas

class DraftInput(BaseModel):
    """Input schema for saving draft."""
    email: EmailStr = Field(..., description="User's email address")
    content: str = Field(..., description="Draft content")
    
    @validator('content')
    def validate_content(cls, v):
        if not v.strip():
            raise ValueError('Content cannot be empty')
        return v.strip()


class DraftResponse(BaseModel):
    """Response schema for draft retrieval."""
    email: str = Field(..., description="User's email address")
    content: str = Field(default="", description="Draft content")
    created_at: str = Field(default="", description="Creation timestamp in ISO format")
    updated_at: str = Field(default="", description="Last update timestamp in ISO format")
