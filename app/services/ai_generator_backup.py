"""
AI content generation service using Gemini API only.
"""
import json
import os
import logging
from typing import Dict, Any, Optional
import asyncio
import google.generativeai as genai
from app.schemas import SAMPLE_OUTLINE

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure Gemini API only
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


def create_system_prompt(num_slides: int, theme: str) -> str:
    """Create a detailed system prompt for AI generation."""
    return f"""
You are an expert presentation designer. Create a complete, detailed presentation with {num_slides} slides.

CRITICAL REQUIREMENTS:
- Generate EXACTLY {num_slides} slides with full content
- Every slide MUST have meaningful content - NO empty slides
- Each slide MUST include 2-4 cards with complete information
- Use theme: {theme}

SLIDE STRUCTURE RULES:
1. First slide: Use "hero" layout with introduction
2. Middle slides: Use "grid" layout with 3-4 detailed cards each
3. Last slide: Use "title_only" layout for conclusion

CONTENT REQUIREMENTS for EACH SLIDE:
- Title: Clear, descriptive (max 100 chars)
- Cards: ALWAYS include 2-4 cards per slide
- Each card MUST have:
  * title: Specific topic (max 80 chars)
  * bullet_points: 3-4 detailed points (max 60 chars each)
  * image_keywords: Relevant search terms
  * icon: Appropriate emoji

EXAMPLE STRUCTURE:
{{
  "title": "Presentation Title Here",
  "theme": "{theme}",
  "slides": [
    {{
      "title": "Giới Thiệu",
      "layout": "hero",
      "subtitle": "Tổng quan về chủ đề",
      "cards": [
        {{
          "title": "Mục tiêu chính",
          "bullet_points": ["Điểm 1 cụ thể", "Điểm 2 cụ thể", "Điểm 3 cụ thể"],
          "image_keywords": "relevant keywords here",
          "icon": "🎯"
        }}
      ]
    }},
    {{
      "title": "Nội dung chính",
      "layout": "grid",
      "cards": [
        {{
          "title": "Khía cạnh 1",
          "bullet_points": ["Chi tiết 1", "Chi tiết 2", "Chi tiết 3"],
          "image_keywords": "specific keywords",
          "icon": "📊"
        }},
        {{
          "title": "Khía cạnh 2", 
          "bullet_points": ["Chi tiết A", "Chi tiết B", "Chi tiết C"],
          "image_keywords": "related keywords",
          "icon": "💡"
        }},
        {{
          "title": "Khía cạnh 3",
          "bullet_points": ["Thông tin 1", "Thông tin 2", "Thông tin 3"],
          "image_keywords": "descriptive keywords",
          "icon": "⚡"
        }}
      ]
    }}
  ]
}}

IMPORTANT: Return ONLY the JSON structure. Ensure ALL {num_slides} slides have complete content with multiple cards each."""


async def generate_with_gemini(prompt: str, num_slides: int, theme: str) -> Optional[Dict[str, Any]]:
    """Generate content using Gemini API."""
    if not GEMINI_API_KEY:
        logger.warning("Gemini API key not found")
        return None
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        system_prompt = create_system_prompt(num_slides, theme)
        
        # Create more detailed user prompt
        detailed_prompt = f"""
{system_prompt}

USER REQUEST: {prompt}

SPECIFIC INSTRUCTIONS:
- Create {num_slides} slides about: {prompt}
- Make sure EVERY slide has complete content
- Include specific details and examples
- Use Vietnamese language for content
- Ensure all {num_slides} slides are fully developed with multiple cards

Generate the complete JSON now:"""
        
        response = await asyncio.to_thread(
            model.generate_content,
            detailed_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.8,
                max_output_tokens=6000,  # Increase token limit for more content
                top_p=0.95,
                top_k=40
            )
        )
        
        if response and response.text:
            logger.info(f"Gemini response length: {len(response.text)} chars")
            
            # Clean the response text
            json_text = response.text.strip()
            
            # Remove markdown formatting
            if json_text.startswith("```json"):
                json_text = json_text[7:]
            elif json_text.startswith("```"):
                json_text = json_text[3:]
            
            if json_text.endswith("```"):
                json_text = json_text[:-3]
            
            # Additional cleaning
            json_text = json_text.strip()
            
            # Parse and validate
            parsed_json = json.loads(json_text)
            
            # Validate that we have the right number of slides
            if "slides" in parsed_json and len(parsed_json["slides"]) == num_slides:
                logger.info(f"Successfully generated {len(parsed_json['slides'])} slides")
                return parsed_json
            else:
                logger.warning(f"Generated {len(parsed_json.get('slides', []))} slides, expected {num_slides}")
                return parsed_json  # Return anyway, validator will fix
            
        else:
            logger.error("Empty response from Gemini")
            return None
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing error: {str(e)}")
        logger.error(f"Response text: {response.text[:500]}...")
        return None
    except Exception as e:
        logger.error(f"Gemini API error: {str(e)}")
        return None


def create_fallback_outline(prompt: str, num_slides: int, theme: str) -> Dict[str, Any]:
    """Create a comprehensive outline when AI APIs are not available."""
    logger.info("Using enhanced fallback outline generation")
    
    # Base template for slides
    base_slides = [
        {
            "title": "Giới Thiệu",
            "layout": "hero",
            "subtitle": f"Tổng quan về {prompt[:30]}",
            "cards": [
                {
                    "title": "Mục Tiêu Chính",
                    "bullet_points": ["Hiểu rõ vấn đề", "Tìm giải pháp", "Áp dụng thực tế"],
                    "image_keywords": "introduction overview goal",
                    "icon": "🎯"
                }
            ]
        },
        {
            "title": "Lợi Ích và Tác Động",
            "layout": "grid",
            "cards": [
                {
                    "title": "Lợi Ích Kinh Tế",
                    "bullet_points": ["Tiết kiệm chi phí", "Tăng hiệu quả", "Đầu tư bền vững"],
                    "image_keywords": "economic benefits money",
                    "icon": "💰"
                },
                {
                    "title": "Tác Động Xã Hội",
                    "bullet_points": ["Cải thiện đời sống", "Tạo việc làm", "Phát triển cộng đồng"],
                    "image_keywords": "social impact community",
                    "icon": "👥"
                },
                {
                    "title": "Lợi Ích Môi Trường",
                    "bullet_points": ["Giảm ô nhiễm", "Bảo vệ tài nguyên", "Phát triển xanh"],
                    "image_keywords": "environment green sustainability",
                    "icon": "🌱"
                }
            ]
        },
        {
            "title": "Phương Pháp Thực Hiện",
            "layout": "grid",
            "cards": [
                {
                    "title": "Bước Chuẩn Bị",
                    "bullet_points": ["Nghiên cứu kỹ lưỡng", "Lập kế hoạch", "Chuẩn bị tài nguyên"],
                    "image_keywords": "preparation planning research",
                    "icon": "📋"
                },
                {
                    "title": "Bước Thực Hiện",
                    "bullet_points": ["Triển khai từng bước", "Giám sát tiến độ", "Điều chỉnh kịp thời"],
                    "image_keywords": "implementation execution progress",
                    "icon": "⚡"
                },
                {
                    "title": "Bước Đánh Giá",
                    "bullet_points": ["Đo lường kết quả", "Rút kinh nghiệm", "Cải tiến liên tục"],
                    "image_keywords": "evaluation measurement improvement",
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
                    "bullet_points": ["Hạn chế tài chính", "Thiếu kỹ năng", "Kháng cự thay đổi"],
                    "image_keywords": "challenges obstacles problems",
                    "icon": "⚠️"
                },
                {
                    "title": "Giải Pháp Khả Thi",
                    "bullet_points": ["Tìm nguồn tài trợ", "Đào tạo nhân lực", "Truyền thông hiệu quả"],
                    "image_keywords": "solutions strategies answers",
                    "icon": "🔧"
                },
                {
                    "title": "Kế Hoạch Dự Phòng",
                    "bullet_points": ["Lộ trình thay thế", "Nguồn lực dự trữ", "Đối tác hỗ trợ"],
                    "image_keywords": "backup plan alternative strategy",
                    "icon": "🛡️"
                }
            ]
        },
        {
            "title": "Kết Luận và Hành Động",
            "layout": "grid",
            "cards": [
                {
                    "title": "Kết Luận Chính",
                    "bullet_points": ["Tầm quan trọng", "Lợi ích lâu dài", "Cần hành động"],
                    "image_keywords": "conclusion summary key points",
                    "icon": "✅"
                },
                {
                    "title": "Bước Tiếp Theo",
                    "bullet_points": ["Lập kế hoạch chi tiết", "Bắt đầu thực hiện", "Theo dõi tiến độ"],
                    "image_keywords": "next steps action plan",
                    "icon": "🚀"
                }
            ]
        }
    ]
    
    # Create outline with exact number of slides requested
    outline = {
        "title": f"{prompt[:50]}{'...' if len(prompt) > 50 else ''}",
        "theme": theme,
        "slides": []
    }
    
    # Generate slides based on requested number
    for i in range(num_slides):
        if i < len(base_slides):
            slide = base_slides[i].copy()
        else:
            # Create additional slides by modifying existing ones
            base_idx = i % len(base_slides)
            slide = base_slides[base_idx].copy()
            slide["title"] = f"{slide['title']} - Phần {i - base_idx + 1}"
        
        outline["slides"].append(slide)
    
    # If only 1-2 slides requested, make sure they have content
    if num_slides == 1:
        outline["slides"] = [base_slides[0]]
    elif num_slides == 2:
        outline["slides"] = [base_slides[0], base_slides[1]]
    
    return outline


async def generate_outline(prompt: str, num_slides: int = 5, theme: str = "modern-blue") -> Dict[str, Any]:
    """
    Main function to generate presentation outline using AI services.
    
    Args:
        prompt: User's presentation request
        num_slides: Number of slides to generate
        theme: Theme name for styling
        
    Returns:
        Dictionary containing the presentation outline
    """
    logger.info(f"Generating outline for: {prompt[:50]}...")
    
    # Try Gemini API only
    outline = await generate_with_gemini(prompt, num_slides, theme)
    
    # Fallback to sample if Gemini fails
    if not outline:
        logger.warning("Gemini API unavailable, using fallback outline")
        outline = create_fallback_outline(prompt, num_slides, theme)
    
    # Ensure the outline has the required structure
    if not isinstance(outline, dict) or "slides" not in outline:
        logger.error("Invalid outline structure, using fallback")
        outline = create_fallback_outline(prompt, num_slides, theme)
    
    logger.info(f"Generated outline with {len(outline.get('slides', []))} slides")
    return outline


async def retry_generation(prompt: str, num_slides: int, theme: str, max_retries: int = 3) -> Dict[str, Any]:
    """
    Retry generation with exponential backoff on failure.
    """
    for attempt in range(max_retries):
        try:
            result = await generate_outline(prompt, num_slides, theme)
            if result and "slides" in result:
                return result
        except Exception as e:
            logger.error(f"Generation attempt {attempt + 1} failed: {str(e)}")
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    # Final fallback
    logger.warning("All generation attempts failed, using fallback")
    return create_fallback_outline(prompt, num_slides, theme)
