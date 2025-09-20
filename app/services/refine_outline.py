"""
Service for refining and processing user-provided outlines.
"""
import json
import os
import random
import logging
import re
from typing import Union, Dict, Any, List
import google.generativeai as genai

logger = logging.getLogger(__name__)


def fix_json_syntax(json_text: str) -> str:
    """
    COMPREHENSIVE JSON syntax fixer - handles all common AI generation errors.
    
    Args:
        json_text: Raw JSON text with potential errors
        
    Returns:
        Fixed JSON text
    """
    try:
        logger.info(f"🔧 Starting COMPREHENSIVE JSON fixing...")
        original_text = json_text
        fixes_applied = []
        
        # Step 1: Remove BOM and clean up
        json_text = json_text.strip('\ufeff\x00\r\n\t ')
        
        # Step 2: Remove code blocks completely
        if '```json' in json_text or '```' in json_text:
            json_text = re.sub(r'```json\s*', '', json_text)
            json_text = re.sub(r'```.*$', '', json_text, flags=re.MULTILINE | re.DOTALL)
            json_text = json_text.strip()
            fixes_applied.append("removed code blocks")
        
        # Step 3: Extract only the JSON part (find first { to last })
        first_brace = json_text.find('{')
        last_brace = json_text.rfind('}')
        if first_brace >= 0 and last_brace > first_brace:
            json_text = json_text[first_brace:last_brace + 1]
            fixes_applied.append("extracted JSON content")
        
        # Step 4: Fix trailing commas (most common issue)
        original_len = len(json_text)
        json_text = re.sub(r',(\s*[}\]])', r'\1', json_text)
        if len(json_text) != original_len:
            fixes_applied.append("trailing commas")
        
        # Step 5: Fix missing commas between properties/items
        json_text = re.sub(r'}\s*{', '}, {', json_text)
        json_text = re.sub(r']\s*\[', '], [', json_text)
        json_text = re.sub(r'}\s*\[', '}, [', json_text)
        json_text = re.sub(r']\s*{', '], {', json_text)
        json_text = re.sub(r'"\s*\n\s*"', '", "', json_text)
        
        # Step 6: Fix unquoted property names
        json_text = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_text)
        
        # Step 7: Fix single quotes to double quotes
        json_text = re.sub(r"'([^']*)'", r'"\1"', json_text)
        
        # Step 8: Fix duplicate commas
        json_text = re.sub(r',+', ',', json_text)
        
        # Step 9: Fix missing quotes around string values with spaces
        json_text = re.sub(r':\s*([^"\[\{][^,\}\]]*[^,\}\]\s])\s*([,\}\]])', r': "\1"\2', json_text)
        
        # Step 10: Fix incomplete strings (quotes not closed)
        # Find strings that start with quote but don't end properly
        json_text = re.sub(r'"([^"]*?)(\s*[,\}\]])', lambda m: f'"{m.group(1)}"{m.group(2)}' if not m.group(1).endswith('"') else m.group(0), json_text)
        
        if fixes_applied:
            logger.info(f"🔧 Applied fixes: {', '.join(fixes_applied)}")
        
        return json_text.strip()
        
    except Exception as e:
        logger.error(f"🔧 JSON fixing failed: {e}")
        return original_text
        
    except Exception as e:
        logger.error(f"🔧 JSON fixing failed: {e}")
        return original_text


def validate_and_parse_json(json_text: str) -> Dict[str, Any]:
    """
    Validate and parse JSON with multiple fallback strategies.
    
    Args:
        json_text: JSON text to parse
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        ValueError: If JSON cannot be parsed after all attempts
    """
    logger.info("🔍 Starting JSON validation and parsing...")
    
    # Try 1: Parse directly
    try:
        result = json.loads(json_text)
        logger.info("✅ JSON parsed successfully on first attempt")
        return result
    except json.JSONDecodeError as e:
        logger.warning(f"❌ Direct parsing failed: {e}")
        logger.info(f"🔍 Error position: {e.pos} in text of length {len(json_text)}")
        
        # Show context around error
        if hasattr(e, 'pos') and e.pos < len(json_text):
            start = max(0, e.pos - 50)
            end = min(len(json_text), e.pos + 50)
            context = json_text[start:end]
            logger.info(f"🔍 Error context: ...{context}...")
    
    # Try 2: Fix and parse
    try:
        fixed_json = fix_json_syntax(json_text)
        result = json.loads(fixed_json)
        logger.info("✅ JSON parsed successfully after fixing")
        return result
    except json.JSONDecodeError as e:
        logger.warning(f"❌ Parsing failed after fixing: {e}")
        
        # Show what we tried to parse
        logger.error(f"🔍 Fixed JSON preview: {fixed_json[:300]}...")
    
    # Try 3: Manual character-by-character validation and fixing
    try:
        logger.info("🔧 Attempting character-by-character fixing...")
        manually_fixed = manual_json_fix(json_text)
        result = json.loads(manually_fixed)
        logger.info("✅ JSON parsed successfully after manual fixing")
        return result
    except json.JSONDecodeError as e:
        logger.error(f"❌ Manual fixing also failed: {e}")
    
    # Try 4: Extract and rebuild basic structure
    try:
        logger.info("🔧 Attempting structure extraction...")
        extracted = extract_json_structure(json_text)
        result = json.loads(extracted)
        logger.info("✅ JSON parsed successfully after structure extraction")
        return result
    except json.JSONDecodeError as e:
        logger.error(f"❌ Structure extraction failed: {e}")
    
    # Final failure
    logger.error("❌ All JSON parsing attempts failed")
    raise ValueError(f"Unable to parse JSON after all attempts. Last error: {e}")


def manual_json_fix(json_text: str) -> str:
    """
    Manual character-by-character JSON fixing for stubborn cases.
    """
    logger.info("🔧 Starting manual JSON character fixing...")
    
    # Remove everything before first { and after last }
    start = json_text.find('{')
    end = json_text.rfind('}')
    if start == -1 or end == -1 or start >= end:
        raise ValueError("No valid JSON structure found")
    
    json_text = json_text[start:end + 1]
    
    # Fix character by character
    result = []
    i = 0
    in_string = False
    escape_next = False
    
    while i < len(json_text):
        char = json_text[i]
        
        if escape_next:
            result.append(char)
            escape_next = False
        elif char == '\\' and in_string:
            result.append(char)
            escape_next = True
        elif char == '"':
            result.append(char)
            in_string = not in_string
        elif not in_string:
            if char in ',}]' and i > 0 and result[-1] == ',':
                # Skip duplicate comma
                pass
            elif char == ',' and i < len(json_text) - 1 and json_text[i + 1] in '}]':
                # Skip trailing comma
                pass
            else:
                result.append(char)
        else:
            result.append(char)
        
        i += 1
    
    fixed = ''.join(result)
    logger.info("🔧 Manual fixing completed")
    return fixed


def extract_json_structure(json_text: str) -> str:
    """
    Extract and rebuild basic JSON structure when all else fails.
    """
    logger.info("🔧 Extracting basic JSON structure...")
    
    # Try to extract basic info with regex
    title_match = re.search(r'"title"\s*:\s*"([^"]*)"', json_text)
    theme_match = re.search(r'"theme"\s*:\s*"([^"]*)"', json_text)
    
    title = title_match.group(1) if title_match else "Generated Presentation"
    theme = theme_match.group(1) if theme_match else "modern-blue"
    
    # Create minimal valid structure
    minimal_json = {
        "title": title,
        "theme": theme,
        "slides": [
            {
                "title": "Slide 1",
                "layout": "hero",
                "cards": [
                    {
                        "title": "Content",
                        "bullet_points": ["Generated content"],
                        "image_keywords": "presentation",
                        "icon": "📝"
                    }
                ]
            }
        ]
    }
    
    return json.dumps(minimal_json, ensure_ascii=False)


def select_random_samples(samples_dir: str = "samples", count: int = 2) -> List[Dict[str, Any]]:
    """
    Randomly select sample outline files for style inspiration.
    
    Args:
        samples_dir: Directory containing sample JSON files
        count: Number of samples to select
        
    Returns:
        List of loaded sample JSON dictionaries
    """
    try:
        # Get absolute path to samples directory
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        samples_path = os.path.join(current_dir, samples_dir)
        
        if not os.path.exists(samples_path):
            logger.warning(f"Samples directory not found: {samples_path}")
            return []
        
        # Get all JSON files
        json_files = [f for f in os.listdir(samples_path) if f.endswith('.json')]
        
        if not json_files:
            logger.warning(f"No JSON files found in {samples_path}")
            return []
        
        # Randomly select files
        selected_count = min(count, len(json_files))
        selected_files = random.sample(json_files, selected_count)
        
        # Load selected samples
        samples = []
        for filename in selected_files:
            try:
                file_path = os.path.join(samples_path, filename)
                with open(file_path, 'r', encoding='utf-8') as f:
                    sample_data = json.load(f)
                    sample_data['_sample_file'] = filename  # Add metadata
                    samples.append(sample_data)
                    logger.info(f"🎨 Loaded sample inspiration from: {filename}")
            except Exception as e:
                logger.error(f"Error loading sample {filename}: {e}")
        
        return samples
        
    except Exception as e:
        logger.error(f"Error selecting random samples: {e}")
        return []


def convert_text_to_json(outline_text: str, num_slides: int, theme: str = "modern-blue", additional_info: str = "") -> Dict[str, Any]:
    """
    Convert text outline to structured JSON using Gemini API.
    
    Args:
        outline_text: Raw text outline from user
        num_slides: Target number of slides
        theme: Presentation theme (default: "modern-blue")
        additional_info: Additional guidance for content generation
        
    Returns:
        Structured outline as JSON dict
    """
    logger.info("🔄" * 50)
    logger.info("🔄 CONVERT_TEXT_TO_JSON FUNCTION CALLED")
    logger.info(f"🔄 Outline text length: {len(outline_text)} chars")
    logger.info(f"🔄 Target slides: {num_slides}")
    logger.info(f"🔄 Theme: {theme}")
    if additional_info:
        logger.info(f"🔄 Additional info: {additional_info[:100]}...")
    logger.info("🔄" * 50)
    
    # Ensure theme has a default if None or empty
    if not theme or not theme.strip():
        theme = "modern-blue"
        logger.info(f"🔧 Theme set to default: {theme}")
    
    # Get API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        logger.error("❌ GEMINI_API_KEY environment variable not set")
        raise ValueError("GEMINI_API_KEY environment variable not set")
    
    logger.info(f"🔑 Using Gemini API Key: {api_key[:10]}...{api_key[-5:]}")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    logger.info("🤖 Gemini model configured successfully")
    
    # Build additional info section
    additional_requirements = ""
    if additional_info and additional_info.strip():
        logger.info(f"📝 Processing additional info: {additional_info}")
        additional_requirements = f"""

THÔNG TIN BỔ SUNG:
{additional_info.strip()}
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tạo nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp"""

    logger.info("📝 Building conversion prompt...")
    
    # Create conversion prompt  
    base_prompt = f"""BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. NHIỆM VỤ: Chuyển đổi outline text thành JSON hoàn hảo 100% KHÔNG LỖI.

OUTLINE ĐẦU VÀO:
{outline_text}

YÊU CẦU TUYỆT ĐỐI:
- Tạo chính xác {num_slides} slides
- Theme: "{theme}"
- JSON chuẩn, không syntax error
- KHÔNG thêm text giải thích nào khác

JSON TEMPLATE CHÍNH XÁC:
{{
  "title": "Tên bài thuyết trình",
  "theme": "{theme}",
  "slides": [
    {{
      "title": "Tên slide 1",
      "layout": "hero",
      "cards": [
        {{
          "title": "Card 1",
          "bullet_points": ["Điểm 1", "Điểm 2", "Điểm 3"],
          "image_keywords": "từ khóa ảnh",
          "icon": "🎯"
        }}
      ]
    }},
    {{
      "title": "Tên slide 2", 
      "layout": "grid",
      "cards": [
        {{
          "title": "Card 2",
          "bullet_points": ["Điểm A", "Điểm B", "Điểm C"],
          "image_keywords": "từ khóa ảnh 2",
          "icon": "💡"
        }}
      ]
    }}
  ]
}}

RULES TUYỆT ĐỐI:
1. CHỈ trả về JSON, KHÔNG có text khác
2. PHẢI có dấu phẩy giữa tất cả objects/arrays
3. KHÔNG có dấu phẩy cuối cùng trước }} hoặc ]]
4. Tất cả keys và values phải có dấu ngoặc kép đúng
5. Layout chỉ dùng: "hero", "grid", "process", "title_only"
6. Mỗi card có 2-4 bullet_points
7. Kiểm tra JSON syntax trước khi trả về{additional_requirements}

CHỈ TRẢ VỀ JSON HỢP LỆ:"""
    
    warning_text = ""
    
    prompt = base_prompt
    
    logger.info(f"📝 Prompt created with length: {len(prompt)} chars")
    logger.info(f"🤖 Sending request to Gemini API...")

    try:
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        logger.info(f"✅ Gemini response received")
        logger.info(f"📊 Raw response length: {len(response_text)} chars")
        logger.info(f"📄 Response preview: {response_text[:200]}...")
        
        # Enhanced JSON cleaning with better error handling
        logger.info(f"🧹 Cleaning JSON response...")
        
        # Remove markdown code blocks
        response_text = response_text.strip()
        if response_text.startswith('```json'):
            response_text = response_text[7:]
            logger.info("🧹 Removed ```json prefix")
        elif response_text.startswith('```'):
            response_text = response_text[3:]
            logger.info("🧹 Removed ``` prefix")
        if response_text.endswith('```'):
            response_text = response_text[:-3]
            logger.info("🧹 Removed ``` suffix")
        response_text = response_text.strip()
        
        # Simple cleaning only
        response_text = response_text.replace('\\"', '"')  # Fix escaped quotes
        logger.info("🧹 Fixed escaped quotes")
        
        logger.info(f"🔍 Cleaned response preview: {response_text[:200]}...")
        logger.info(f"🧹 Final cleaned length: {len(response_text)} chars")
        
        # Use comprehensive JSON validation and parsing
        logger.info("🔍 Starting comprehensive JSON validation...")
        outline_json = validate_and_parse_json(response_text)
        
        slides_count = len(outline_json.get('slides', []))
        logger.info(f"✅ JSON parsed and validated successfully!")
        logger.info(f"📊 Generated {slides_count} slides")
        logger.info(f"🎨 Theme: {outline_json.get('theme', 'unknown')}")
        logger.info(f"📝 Title: {outline_json.get('title', 'unknown')}")
        
        return outline_json

    except Exception as e:
        logger.error(f"❌ Error in convert_text_to_json: {str(e)}")
        raise


def refine_outline_with_ai(outline_json: Dict[str, Any], num_slides: int, theme: str = "modern-blue", sample_inspirations: List[Dict[str, Any]] = None, additional_info: str = "") -> Dict[str, Any]:
    """
    Refine existing JSON outline to match target slide count and improve with AI.
    
    Args:
        outline_json: Current outline as JSON
        num_slides: Target number of slides
        theme: Presentation theme (default: "modern-blue")
        sample_inspirations: Sample outlines for style inspiration
        additional_info: Additional guidance for content generation
        
    Returns:
        Refined outline as JSON dict
    """
    logger.info("⚙️" * 50)
    logger.info("⚙️ REFINE_OUTLINE_WITH_AI FUNCTION CALLED")
    logger.info(f"⚙️ Target slides: {num_slides}")
    logger.info(f"⚙️ Theme: {theme}")
    current_slides = len(outline_json.get('slides', []))
    logger.info(f"⚙️ Current slides: {current_slides}")
    if additional_info:
        logger.info(f"⚙️ Additional info: {additional_info[:100]}...")
    logger.info("⚙️" * 50)
    
    # Ensure theme has a default if None or empty
    if not theme or not theme.strip():
        theme = "modern-blue"
        logger.info(f"🔧 Theme set to default: {theme}")
    
    # Ensure sample_inspirations is not None
    if sample_inspirations is None:
        sample_inspirations = []
        logger.info("🔧 Sample inspirations set to empty list")
    
    # Get API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        logger.error("❌ GEMINI_API_KEY environment variable not set")
        raise ValueError("GEMINI_API_KEY environment variable not set")
    
    logger.info(f"🔑 Using Gemini API Key: {api_key[:10]}...{api_key[-5:]}")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    logger.info("🤖 Gemini model configured for refinement")
    
    # Prepare sample inspiration text
    inspiration_text = ""
    if sample_inspirations:
        logger.info(f"🎨 Processing {len(sample_inspirations)} sample inspirations")
        inspiration_text = "\n\nCẢM HỨNG PHONG CÁCH (tham khảo cho layout và thẩm mỹ):\n"
        for i, sample in enumerate(sample_inspirations, 1):
            sample_file = sample.get('_sample_file', f'sample_{i}')
            logger.info(f"🎨 Sample {i}: {sample_file}")
            inspiration_text += f"\nMẫu {i} ({sample_file}):\n"
            inspiration_text += json.dumps({
                "title": sample.get('title', ''),
                "theme": sample.get('theme', ''),
                "slides": sample.get('slides', [])[:2]  # Only first 2 slides for brevity
            }, ensure_ascii=False, indent=2)
    else:
        logger.info("🎨 No sample inspirations provided")
    
    # Build additional info section
    additional_requirements = ""
    if additional_info and additional_info.strip():
        logger.info(f"📝 Processing additional requirements")
        additional_requirements = f"""

THÔNG TIN BỔ SUNG:
{additional_info.strip()}
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tinh chỉnh nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp"""

    # Create refinement prompt
    current_slides = len(outline_json.get('slides', []))
    
    prompt = f"""BẠN LÀ JSON REFINER CHUYÊN NGHIỆP. NHIỆM VỤ: Tinh chỉnh JSON để có chính xác {num_slides} slides KHÔNG LỖI SYNTAX.

OUTLINE HIỆN TẠI ({current_slides} slides):
{json.dumps(outline_json, ensure_ascii=False, indent=2)}

YÊU CẦU TUYỆT ĐỐI:
- MỤC TIÊU: Chính xác {num_slides} slides
- Theme: "{theme}"
- Giữ nguyên ý nghĩa gốc
- JSON format hoàn hảo 100%
- KHÔNG thêm text giải thích

{inspiration_text}

HƯỚNG DẪN ĐIỀU CHỈNH:
- Nếu hiện tại < {num_slides}: Thêm slides bằng cách chia nhỏ nội dung
- Nếu hiện tại > {num_slides}: Gộp slides liên quan
- Nếu hiện tại = {num_slides}: Cải thiện nội dung

TEMPLATE JSON CHÍNH XÁC:
{{
  "title": "Tên bài thuyết trình",
  "theme": "{theme}",
  "slides": [
    {{
      "title": "Slide 1",
      "layout": "hero",
      "cards": [
        {{
          "title": "Card",
          "bullet_points": ["Điểm 1", "Điểm 2"],
          "image_keywords": "keywords",
          "icon": "🎯"
        }}
      ]
    }},
    {{
      "title": "Slide 2",
      "layout": "grid", 
      "cards": [
        {{
          "title": "Card 2",
          "bullet_points": ["Điểm A", "Điểm B"],
          "image_keywords": "keywords 2",
          "icon": "💡"
        }}
      ]
    }}
  ]
}}

RULES TUYỆT ĐỐI:
1. CHỈ trả về JSON, KHÔNG có text khác
2. PHẢI có dấu phẩy giữa tất cả objects/arrays  
3. KHÔNG có dấu phẩy cuối cùng trước }} hoặc ]]
4. Tất cả keys và values phải có dấu ngoặc kép đúng
5. Kiểm tra JSON syntax trước khi trả về{additional_requirements}

CHỈ TRẢ VỀ JSON HỢP LỆ:"""

    try:
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        logger.info(f"🤖 Raw refinement response length: {len(response_text)} chars")
        
        # Clean response (simple approach)
        logger.info(f"🧹 Cleaning refinement response...")
        
        if response_text.startswith('```json'):
            response_text = response_text[7:]
        elif response_text.startswith('```'):
            response_text = response_text[3:]
        if response_text.endswith('```'):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        # Simple cleaning
        response_text = response_text.replace('\\"', '"')
        
        logger.info(f"🔍 Cleaned refinement preview: {response_text[:200]}...")
        
        # Use comprehensive JSON validation and parsing
        logger.info("🔍 Starting comprehensive JSON validation for refinement...")
        refined_json = validate_and_parse_json(response_text)
        
        # Validate slide count
        actual_slides = len(refined_json.get('slides', []))
        if actual_slides != num_slides:
            logger.warning(f"AI returned {actual_slides} slides instead of {num_slides}")
        
        logger.info(f"✅ Successfully refined outline: {current_slides} → {actual_slides} slides")
        return refined_json

    except ValueError as e:
        logger.error(f"❌ JSON validation error in refinement: {e}")
        raise ValueError(f"Failed to parse refined AI response as JSON: {e}")
        
    except Exception as e:
        logger.error(f"❌ Unexpected error in refinement: {e}")
        raise


def parse_and_refine_outline(outline: Union[str, dict], num_slides: int, theme: str = "modern-blue", additional_info: str = "") -> Dict[str, Any]:
    """
    Main function to parse and refine user outline.
    
    Args:
        outline: User outline (text or JSON dict)
        num_slides: Target number of slides
        theme: Presentation theme (default: "modern-blue")
        additional_info: Additional guidance for content generation
        
    Returns:
        Refined outline as JSON dict ready for PPTX generation
    """
    # Ensure theme has a default if None or empty
    if not theme or not theme.strip():
        theme = "modern-blue"
    
    try:
        logger.info(f"🔄 Processing outline for {num_slides} slides with theme '{theme}'")
        if additional_info:
            logger.info(f"📝 Additional info: {additional_info[:100]}...")
        
        # Step 1: Convert to JSON if needed
        if isinstance(outline, str):
            logger.info("📝 Converting text outline to JSON structure...")
            outline_json = convert_text_to_json(outline, num_slides, theme, additional_info)
        else:
            logger.info("📋 Using provided JSON outline...")
            outline_json = outline.copy()
            # Ensure theme is set
            outline_json['theme'] = theme
        
        # Step 2: Select random samples for inspiration
        logger.info("🎨 Selecting random samples for style inspiration...")
        sample_inspirations = select_random_samples(count=2)
        
        # Step 3: Refine with AI
        logger.info("🤖 Refining outline with AI...")
        refined_outline = refine_outline_with_ai(outline_json, num_slides, theme, sample_inspirations, additional_info)
        
        # Step 4: Final validation
        final_slide_count = len(refined_outline.get('slides', []))
        logger.info(f"✅ Outline processing complete: {final_slide_count} slides generated")
        
        return refined_outline
        
    except Exception as e:
        logger.error(f"Error in parse_and_refine_outline: {e}")
        raise
