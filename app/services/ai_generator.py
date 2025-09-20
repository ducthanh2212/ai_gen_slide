"""
Simplified AI content generation service using Gemini API only.
"""
import json
import os
import logging
from typing import Dict, Any, Optional
import asyncio
import google.generativeai as genai
from .template_manager import template_manager

# Configure logging
logger = logging.getLogger(__name__)

# Note: Don't load API key here - it will be loaded dynamically


def create_simple_prompt(prompt: str, num_slides: int, theme: str = "modern-blue", additional_info: str = "") -> str:
    """Create a simple, direct prompt for Gemini with random template reference."""
    
    # Ensure theme has a default if None or empty
    if not theme or not theme.strip():
        theme = "modern-blue"
    
    # Get random template as reference
    reference_template = template_manager.get_random_template()
    template_name = reference_template.get('_template_name', 'unknown')
    
    # Log template selection details
    logger.info(f"🎯 Sử dụng template '{template_name}' để tạo prompt cho AI")
    logger.info(f"📋 Template gốc có: {len(reference_template.get('slides', []))} slides, theme: {reference_template.get('theme', 'unknown')}")
    logger.info(f"💡 Đang tạo {num_slides} slides mới với theme '{theme}' dựa trên cấu trúc của template '{template_name}'")
    
    # Create shorter reference (first 2 slides only to save tokens)
    reference_slides = reference_template.get('slides', [])[:2]
    short_reference = {
        "title": reference_template.get('title', ''),
        "theme": reference_template.get('theme', ''),
        "slides": reference_slides
    }
    
    reference_json = json.dumps(short_reference, ensure_ascii=False, indent=2)
    
    # Build additional info section
    additional_requirements = ""
    if additional_info and additional_info.strip():
        additional_requirements = f"""

THÔNG TIN BỔ SUNG:
{additional_info.strip()}
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tạo nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp"""
    
    return f"""BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. Tạo JSON hoàn hảo cho bài thuyết trình "{prompt}".

TEMPLATE CHUẨN:
{reference_json}

YÊU CẦU:
- Chủ đề: "{prompt}"
- Số slides: {num_slides}
- Theme: "{theme}"
- JSON format hoàn hảo

QUY TẮC JSON:
1. CHỈ trả về JSON, không text khác
2. Đảm bảo có dấu phẩy giữa các object
3. Không dấu phẩy cuối trước {{}} hoặc []
4. Layout: hero, grid, title_only, process
5. Mỗi card 2-4 bullet_points
6. Bullet points max 50 ký tự{additional_requirements}

JSON OUTPUT:"""


async def generate_with_gemini(prompt: str, num_slides: int, theme: str = "modern-blue", additional_info: str = "") -> Optional[Dict[str, Any]]:
    """Generate content using Gemini API with simplified prompt."""
    # Get API key dynamically
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("❌ Gemini API key not found in environment variables")
        return None
    
    try:
        logger.info(f"🤖 Starting Gemini API call for prompt: '{prompt[:50]}...'")
        logger.info(f"🔑 Using API Key: {api_key[:10]}...{api_key[-5:]}")
        if additional_info:
            logger.info(f"📝 Additional info: {additional_info[:100]}...")
        
        # Configure Gemini with fresh API key
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        gemini_prompt = create_simple_prompt(prompt, num_slides, theme, additional_info)
        logger.info(f"📝 Prompt length: {len(gemini_prompt)} characters")
        
        response = await asyncio.to_thread(
            model.generate_content,
            gemini_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=5000,
                top_p=0.9,
                top_k=40
            )
        )
        
        if response and response.text:
            logger.info(f"✅ Gemini response length: {len(response.text)} chars")
            logger.info(f"📄 Response preview: {response.text[:200]}...")
            
            # Clean JSON response
            json_text = response.text.strip()
            
            # Remove markdown formatting
            if json_text.startswith("```json"):
                json_text = json_text[7:]
            elif json_text.startswith("```"):
                json_text = json_text[3:]
            
            if json_text.endswith("```"):
                json_text = json_text[:-3]
            
            json_text = json_text.strip()
            
            # Parse JSON
            parsed_json = json.loads(json_text)
            
            # Validate slides count
            slides_count = len(parsed_json.get("slides", []))
            if slides_count == num_slides:
                logger.info(f"🎯 Successfully generated {slides_count} slides using Gemini AI")
                return parsed_json
            else:
                logger.warning(f"⚠️ Generated {slides_count} slides, expected {num_slides}")
                # Still return, validator will handle
                return parsed_json
        else:
            logger.error("❌ Empty or invalid response from Gemini API")
            return None
            
    except json.JSONDecodeError as e:
        logger.error(f"❌ JSON parsing error: {str(e)}")
        if response and response.text:
            logger.error(f"📄 Full response that failed to parse: {response.text}")
        return None
    except Exception as e:
        logger.error(f"❌ Gemini API error: {str(e)}")
        return None


def create_fallback_outline(prompt: str, num_slides: int, theme: str = "modern-blue") -> Dict[str, Any]:
    """Create a comprehensive fallback outline when Gemini fails."""
    logger.warning(f"🔄 Using fallback template generation for prompt: '{prompt[:50]}...'")
    logger.info("📝 This means Gemini API failed - check logs above for details")
    
    # Ensure theme has a default if None or empty
    if not theme or not theme.strip():
        theme = "modern-blue"
    
    # Comprehensive slide templates
    slide_templates = [
        {
            "title": "Giới Thiệu",
            "layout": "hero",
            "subtitle": f"Tổng quan về {prompt[:30]}",
            "cards": [
                {
                    "title": "Mục Tiêu Chính",
                    "bullet_points": ["Hiểu rõ chủ đề", "Nắm bắt giải pháp", "Áp dụng thực tế"],
                    "image_keywords": "introduction overview presentation",
                    "icon": "🎯"
                }
            ]
        },
        {
            "title": "Lợi Ích và Ý Nghĩa",
            "layout": "grid",
            "cards": [
                {
                    "title": "Lợi Ích Kinh Tế",
                    "bullet_points": ["Tiết kiệm chi phí", "Tăng hiệu quả", "ROI cao"],
                    "image_keywords": "economic benefits money growth",
                    "icon": "💰"
                },
                {
                    "title": "Tác Động Xã Hội",
                    "bullet_points": ["Cải thiện đời sống", "Tạo việc làm", "Phát triển"],
                    "image_keywords": "social impact community people",
                    "icon": "👥"
                },
                {
                    "title": "Giá Trị Dài Hạn",
                    "bullet_points": ["Bền vững", "Đổi mới", "Cạnh tranh"],
                    "image_keywords": "sustainability future innovation",
                    "icon": "🌱"
                }
            ]
        },
        {
            "title": "Phương Pháp Thực Hiện",
            "layout": "grid",
            "cards": [
                {
                    "title": "Giai Đoạn Chuẩn Bị",
                    "bullet_points": ["Nghiên cứu", "Lập kế hoạch", "Chuẩn bị"],
                    "image_keywords": "preparation planning strategy",
                    "icon": "📋"
                },
                {
                    "title": "Giai Đoạn Triển Khai",
                    "bullet_points": ["Thực hiện", "Giám sát", "Điều chỉnh"],
                    "image_keywords": "implementation execution action",
                    "icon": "⚡"
                },
                {
                    "title": "Giai Đoạn Đánh Giá",
                    "bullet_points": ["Đo lường", "Phân tích", "Cải tiến"],
                    "image_keywords": "evaluation analysis improvement",
                    "icon": "📊"
                }
            ]
        },
        {
            "title": "Thách Thức và Giải Pháp",
            "layout": "grid",
            "cards": [
                {
                    "title": "Thách Thức Chính",
                    "bullet_points": ["Hạn chế nguồn lực", "Kháng cự thay đổi", "Cạnh tranh"],
                    "image_keywords": "challenges problems obstacles",
                    "icon": "⚠️"
                },
                {
                    "title": "Giải Pháp Khả Thi",
                    "bullet_points": ["Tối ưu tài nguyên", "Đào tạo", "Hợp tác"],
                    "image_keywords": "solutions strategies answers",
                    "icon": "🔧"
                }
            ]
        },
        {
            "title": "Kết Luận",
            "layout": "title_only",
            "subtitle": "Cam kết hành động để đạt được mục tiêu"
        }
    ]
    
    # Create outline with exact number of slides
    outline = {
        "title": prompt[:50] + ("..." if len(prompt) > 50 else ""),
        "theme": theme,
        "slides": []
    }
    
    # Generate exact number of slides
    for i in range(num_slides):
        if i < len(slide_templates):
            slide = slide_templates[i].copy()
        else:
            # Create additional slides based on existing templates
            template_idx = (i - 1) % (len(slide_templates) - 1) + 1  # Skip first template
            slide = slide_templates[template_idx].copy()
            slide["title"] = f"{slide['title']} - Phần {i - template_idx + 1}"
        
        outline["slides"].append(slide)
    
    return outline


async def generate_outline(prompt: str, num_slides: int = 5, theme: str = "modern-blue", additional_info: str = "") -> Dict[str, Any]:
    """
    Main function to generate presentation outline using Gemini AI.
    
    Args:
        prompt: User's presentation request
        num_slides: Number of slides to generate (2-20)
        theme: Theme name for styling
        additional_info: Additional guidance for content generation
        
    Returns:
        Dictionary containing the presentation outline
    """
    logger.info("🎯" * 30)
    logger.info("🎯 GENERATE_OUTLINE FUNCTION CALLED")
    logger.info(f"🎯 Prompt: {prompt}")
    logger.info(f"🎯 Slides: {num_slides}")
    logger.info(f"🎯 Theme: {theme}")
    if additional_info:
        logger.info(f"🎯 Additional Info: {additional_info}")
    logger.info("🎯" * 30)
    
    logger.info(f"Generating outline: '{prompt[:50]}...' ({num_slides} slides, theme: {theme})")
    
    # Validate inputs
    num_slides = max(1, min(20, num_slides))  # Limit between 1-20
    
    # Try Gemini API first
    logger.info(f"🔍 Attempting to generate outline using Gemini AI...")
    outline = await generate_with_gemini(prompt, num_slides, theme, additional_info)
    
    # Fallback if Gemini fails
    if not outline:
        logger.warning("❌ Gemini API failed, using template-based fallback")
        outline = template_manager.get_fallback_template(prompt, num_slides, theme)
        if outline and outline.get('_template_name'):
            logger.info(f"Slides was choosen: {outline.get('_template_name')} (fallback)")
    else:
        logger.info("✅ Successfully used Gemini AI for content generation")
    
    # Final validation
    if not isinstance(outline, dict) or "slides" not in outline:
        logger.error("Invalid outline structure, creating emergency fallback")
        outline = template_manager.get_fallback_template(prompt, num_slides, theme)
    
    actual_slides = len(outline.get("slides", []))
    logger.info(f"Generated outline with {actual_slides} slides")
    
    return outline


async def retry_generation(prompt: str, num_slides: int, theme: str, additional_info: str = "", max_retries: int = 2) -> Dict[str, Any]:
    """
    Retry generation with limited attempts.
    
    Args:
        prompt: User prompt
        num_slides: Number of slides
        theme: Theme name
        additional_info: Additional guidance for content generation
        max_retries: Maximum retry attempts
        
    Returns:
        Generated outline
    """
    for attempt in range(max_retries + 1):
        try:
            result = await generate_outline(prompt, num_slides, theme, additional_info)
            if result and "slides" in result and len(result["slides"]) > 0:
                logger.info(f"Generation successful on attempt {attempt + 1}")
                return result
        except Exception as e:
            logger.error(f"Generation attempt {attempt + 1} failed: {str(e)}")
            if attempt < max_retries:
                await asyncio.sleep(1)  # Brief delay between retries
    
    # Final fallback
    logger.warning("All generation attempts failed, using template fallback")
    return template_manager.get_fallback_template(prompt, num_slides, theme)
