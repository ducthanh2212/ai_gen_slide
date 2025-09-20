You are an expert Python developer. Build a complete, working Python project from scratch based on the following specifications. The project is a backend API that clones the core functionality of Gamma.app: Users input a prompt (e.g., "Create a 5-slide presentation on energy saving tips"), the API uses AI to generate structured content, then creates a beautiful PowerPoint (.pptx) file with templates inspired by Gamma.app (clean, modern design: rounded cards, subtle gradients, shadows, harmonious colors, auto-fit text, responsive layouts). The output is a downloadable PPTX file. No frontend/web UI needed—focus on API only.
Project Goals and Scope

Core Features:

POST API endpoint: Receive prompt, optional params (e.g., num_slides, theme).
Use AI (Gemini API preferred, fallback to OpenAI) to generate JSON outline: Slides with titles, content (bullets), layout types (e.g., grid, hero), image keywords.
Validate JSON: Ensure no placeholders, text short, structure correct.
Generate PPTX: Use predefined templates (5-10 layouts like Gamma: hero with image/text, grid cards, process flows). Include rounded cards, shadows, gradients, icons (use placeholders or Unicode), auto-fit text to avoid overflow.
Handle images: Fetch from Unsplash (or similar) based on keywords, resize/crop to fit (objectFit: cover-like).
Export: Save PPTX temporarily, return download URL (use local storage or S3 for production).


Assumptions:

Stateless API (no DB needed initially).
Handle errors gracefully (e.g., AI failure → retry).
Focus on aesthetics: Slides must look professional (not "ugly" – avoid text overflow, mismatched colors).
Limit to static PPTX (no animations yet).


Non-Goals: No user auth, no web hosting (but make it deployable), no advanced features like real-time editing.

Tech Stack

Python 3.10+.
FastAPI for API framework (async, with Swagger docs).
python-pptx for generating PPTX files.
google-generativeai (for Gemini API) or openai (fallback).
requests for API calls (e.g., Unsplash).
Pillow for image processing (resize/crop).
pydantic for JSON validation/schema.
dotenv for env vars (API keys).
Optional: boto3 for S3 storage (comment out if not needed).
Dependencies: Install via pip install fastapi uvicorn python-pptx google-generativeai requests pillow pydantic python-dotenv.

Project Structure
Create the following folder structure exactly:
textauto_slide_generator/
├── app/
│   ├── __init__.py
│   ├── main.py  # FastAPI app entry point
│   ├── schemas.py  # Pydantic models for JSON schema/validation
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ai_generator.py  # Functions to call Gemini/OpenAI for JSON outline
│   │   ├── pptx_builder.py  # Core logic to build PPTX from JSON (templates, layouts)
│   │   ├── image_handler.py  # Fetch/resize images
│   │   └── validator.py  # Validate JSON
│   └── utils/
│       ├── __init__.py
│       └── file_utils.py  # Save PPTX, generate unique filenames
├── templates/  # Predefined themes (JSON or code constants)
│   └── themes.py  # Define Gamma-like themes (colors, fonts, layouts)
├── samples/  # Sample JSON for testing
│   └── sample_outline.json
├── .env  # API keys (gitignore this)
├── requirements.txt  # List dependencies
├── README.md  # Project docs, setup instructions
└── run.sh  # Script to run: uvicorn app.main:app --reload

Ignore .gitignore, but suggest adding .env, pycache.

Detailed Requirements and Implementation Steps
Implement the project in phases. Generate code for each file as described.

Setup and Main API (app/main.py):

Create FastAPI app.
Endpoint: POST /generate-presentation

Input: JSON body with { "prompt": str (required), "num_slides": int (default 5), "theme": str (default "modern-blue") }.
Output: JSON { "status": "success", "download_url": str } or error.


Use dotenv to load env vars: GEMINI_API_KEY, UNSPLASH_API_KEY.
Include Swagger docs.


Schemas (app/schemas.py):

Use Pydantic BaseModel for input/validation.
Define PresentationInput: prompt, num_slides, theme.
Define SlideOutline (JSON from AI): List of dicts with:

title: str
layout: str (e.g., "hero", "grid", "process")
cards: List[dict] (for grid/process: title, bullet_points: List[str], image_keywords: str, icon: str optional)
background_color: str optional
Other fields: title_style (dict: font_size, color, etc.), etc.


Example schema enforcement.


AI Generator (app/services/ai_generator.py):

Function: generate_outline(prompt, num_slides, theme) → dict (JSON outline).
Call Gemini API (or OpenAI) with system prompt: "Generate a JSON presentation outline for [prompt]. [num_slides] slides. Each slide: title, layout (hero/grid/process), cards (title, bullets short <50 chars, image_keywords relevant). Suggest beautiful layouts like Gamma.app. Output JSON only."
Handle response: Parse JSON, retry on error.
Fallback: If no API key, use sample JSON.


Validator (app/services/validator.py):

Function: validate_outline(outline: dict) → bool or raise error.
Check: No empty fields, text lengths short, valid layouts.
Auto-trim: If bullet >50 chars, shorten.


PPTX Builder (app/services/pptx_builder.py):

Core function: build_pptx(outline: dict, theme: str) → str (file path).
Use python-pptx: Create Presentation().
Predefine themes in templates/themes.py: Dicts with colors (e.g., primary: "#007BFF"), fonts ("Arial"), layouts.
Loop slides: Add slide, apply background (gradient if theme).
Layouts:

Hero: Image left (50%), text/bullets right.
Grid: Responsive cards (calculate rows/cols, rounded rectangles, shadows).
Process: Cards connected by lines/arrows.


Add elements: Text with auto-fit (text_frame.fit_text()), shapes for cards (add_shape with msoShapeRoundedRectangle, shadow).
Aesthetics: Rounded corners (radius=Pt(8)), shadows (shape.shadow.visible=True), gradients (fill.gradient()).
Text: Use Inches for positions, Pt for sizes, RGBColor for colors. Avoid overflow: Set margins, line_spacing=1.2.


Image Handler (app/services/image_handler.py):

Function: fetch_and_process_image(keywords: str) → bytes (image data).
Call Unsplash API: Search photos, get URL.
Use Pillow: Resize/crop to fit card (e.g., Image.open().resize((width, height), Image.ANTIALIAS), crop for 'cover').
Insert: slide.shapes.add_picture(image_stream, left, top, width, height).


Utils (app/utils/file_utils.py):

Save PPTX: Generate unique name (UUID), save to "slides/" folder.
Return temp URL (e.g., "http://localhost:8000/slides/file.pptx" – serve static in FastAPI if needed).


Templates (templates/themes.py):

Define classes or dicts: e.g., ModernBlue = {"background": RGBColor(227, 242, 253), "accent": RGBColor(0, 123, 255), "font": "Arial"}.
3-5 themes.


Samples (samples/sample_outline.json):

Example JSON:
json{
  "title": "Mẹo Tiết Kiệm Điện",
  "slides": [
    {
      "title": "Lợi Ích",
      "layout": "grid",
      "cards": [
        {"title": "Giảm Chi Phí", "bullet_points": ["Hóa đơn thấp", "Tiết kiệm gia đình"], "image_keywords": "money saving"},
        {"title": "Bảo Vệ Môi Trường", "bullet_points": ["Giảm CO2", "Bảo vệ tài nguyên"], "image_keywords": "green energy"}
      ]
    }
  ]
}



README.md:

Setup: pip install -r requirements.txt, cp .env.example .env, fill keys.
Run: uvicorn app.main:app --reload.
Test: curl POST with sample prompt.



Best Practices and Edge Cases

Error handling: Log exceptions, return 500 on failure.
Performance: Async for API calls.
Testing: Add unit tests (pytest) for validator, builder.
Aesthetics Focus: Ensure no text overflow (use fit_text), images high-res, colors harmonious.
Scalability: Comment code for S3 upload.
Generate full code: Start with structure, then fill files. Make it modular, clean, with comments.

Build the entire project now, generating code file by file.