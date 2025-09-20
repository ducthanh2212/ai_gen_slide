# Auto Slide Generator

A powerful Python backend API that creates beautiful PowerPoint presentations from text prompts, inspired by Gamma.app's clean and modern design.

## 🌟 Features

- **AI-Powered Content Generation**: Uses Gemini API to generate structured presentation content
- **Beautiful Templates**: 5 Gamma.app-inspired themes with clean design, rounded cards, gradients, and shadows
- **Multiple Layouts**: Hero, grid, process flow, title-only, and more layout options
- **Smart Image Integration**: Automatic image fetching from Unsplash with intelligent resizing
- **Content Validation**: Ensures high-quality output with automatic text optimization
- **RESTful API**: FastAPI-powered with automatic documentation
- **File Management**: Automatic cleanup and secure file handling
- **Google Drive Integration**: OAuth login and direct upload to Google Drive
- **User Outline Processing**: Convert and refine custom outlines

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- API keys for AI services (optional, has fallback)

### Installation

1. **Clone and setup:**
```bash
cd auto_slide_generator
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
copy .env.example .env
# Edit .env with your API keys
```

3. **Run the server:**
```bash
uvicorn app.main:app --reload
```

4. **Access the API:**
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## 🔧 Configuration

### Required API Keys

Add these to your `.env` file:

```env
GEMINI_API_KEY=your_gemini_api_key_here
UNSPLASH_API_KEY=your_unsplash_api_key_here

# Google OAuth Configuration (for Drive integration)
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
```

**Note**: 
- Gemini API key is required for AI content generation
- Unsplash API key is optional (will use placeholder images)
- Google OAuth credentials are optional (for Google Drive upload feature)
- System will use fallback content if API keys are not available

### Google OAuth Setup (Optional)

For Google Drive integration:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Google Drive API and Google OAuth2 API
4. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
5. Set application type to "Web application"
6. Add authorized redirect URI: `http://localhost:8000/auth/google/callback`
7. Copy Client ID and Client Secret to your `.env` file

### Available Themes

- `modern-blue` (default) - Professional blue theme
- `elegant-gray` - Sophisticated grayscale
- `vibrant-green` - Fresh and energetic
- `warm-orange` - Creative and warm
- `deep-purple` - Luxury and premium

## 📖 API Usage

### Generate Presentation

**Endpoint**: `POST /generate-presentation`

**⚠️ UPDATED BEHAVIOR**: This endpoint now returns PPTX bytes directly as `StreamingResponse` for better frontend integration.

**Request Body**:
```json
{
  "prompt": "Create a 5-slide presentation on energy saving tips",
  "num_slides": 5,
  "theme": "modern-blue",
  "additional_info": "Nội dung hướng tới trẻ nhỏ, sử dụng từ dễ hiểu, không chứa nội dung bạo lực"
}
```

**Response**: Returns PPTX file bytes as `StreamingResponse`
- **Content-Type**: `application/vnd.openxmlformats-officedocument.presentationml.presentation`
- **Headers**: 
  - `Content-Disposition`: `inline; filename=presentation_abc123.pptx`
  - `X-Presentation-ID`: `unique-id-for-drive-upload` (for frontend to use with export endpoint)

**Usage**:
```bash
# Download PPTX directly 
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "AI in healthcare", "num_slides": 5}' \
  --output "presentation.pptx"
```

### Generate from User Outline (New!)

**Endpoint**: `POST /generate-from-outline`

**⚠️ UPDATED BEHAVIOR**: This endpoint now returns PPTX bytes directly as `StreamingResponse` for better frontend integration.

This new endpoint allows you to provide your own outline and refine it to the exact number of slides you want!

**Request Body**:
```json
{
  "outline": "Slide 1: Introduction\n- Welcome message\n- Agenda overview\nSlide 2: Main Content\n- Key points\n- Examples",
  "num_slides": 3,
  "theme": "modern-green",
  "additional_info": "Phù hợp với học sinh tiểu học, ngôn ngữ đơn giản"
}
```

Or provide a JSON outline:
```json
{
  "outline": {
    "title": "My Presentation",
    "slides": [
      {
        "title": "Introduction",
        "layout": "hero",
        "cards": [{"title": "Welcome", "bullet_points": ["Point 1", "Point 2"]}]
      }
    ]
  },
  "num_slides": 4,
  "theme": "vibrant-purple",
  "additional_info": "Dành cho doanh nhân, tập trung vào ROI và hiệu quả kinh doanh"
}
```

**Features**:
- 📝 **Text or JSON input**: Provide outline as simple text or structured JSON
- 🎯 **Exact slide count**: System intelligently adjusts to your desired number of slides
- 🎨 **Style inspiration**: Randomly selects sample presentations for beautiful layouts
- 🔄 **Smart expansion**: Adds details and examples without changing your original meaning
- ✨ **Professional design**: Creates Gamma.app-like beautiful presentations

**Response**: Returns PPTX file bytes as `StreamingResponse` (same as `/generate-presentation`)

**Usage**:
```bash
# Download PPTX directly from outline
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{"outline": "Slide 1: Intro\nSlide 2: Main", "num_slides": 3}' \
  --output "from_outline.pptx"
```

### Example with cURL

```bash
# Generate from text outline with additional info
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: Intro - Welcome\nSlide 2: Main topic - Details\nSlide 3: Conclusion",
    "num_slides": 4,
    "theme": "modern-blue",
    "additional_info": "Dành cho trẻ em 6-12 tuổi, ngôn ngữ đơn giản, vui nhộn"
  }'

# Generate from JSON outline for business audience
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": {"title": "My Topic", "slides": [{"title": "Overview", "layout": "hero"}]},
    "num_slides": 3,
    "theme": "vibrant-green",
    "additional_info": "Doanh nhân, tập trung hiệu quả kinh doanh, ROI cao"
  }'
```

### Original Generate Presentation with additional_info

```bash
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Create a presentation about renewable energy benefits",
    "num_slides": 4,
    "theme": "vibrant-green",
    "additional_info": "Học sinh trung học, dễ hiểu, có ví dụ thực tế"
  }'
```

### Download Presentation

Access the generated file directly via the download URL or use:

**Endpoint**: `GET /presentation/{filename}`

## 🔗 Google Drive Integration

Upload your generated presentations directly to Google Drive with OAuth2 authentication.

### Step 1: Initiate Google Login

**Endpoint**: `GET /auth/google`

**Response**:
```json
{
  "redirect_url": "https://accounts.google.com/o/oauth2/auth?...",
  "state": "security-token"
}
```

**Usage**:
```bash
curl "http://localhost:8000/auth/google"
```

### Step 2: Handle OAuth Callback

After user authorizes in Google, they'll be redirected to your callback URL.

**Endpoint**: `GET /auth/google/callback?code=...&state=...`

**Response**:
```json
{
  "access_token": "ya29.a0AfH6SMC...",
  "user_email": "user@gmail.com",
  "user_name": "John Doe",
  "expires_in": 3600
}
```

### Step 3: Upload to Google Drive

**Endpoint**: `POST /upload-to-drive`

**Request Body**:
```json
{
  "presentation_id": "unique-id-from-generation",
  "access_token": "ya29.a0AfH6SMC...",
  "folder_id": "optional-drive-folder-id",
  "file_name": "My Presentation.pptx"
}
```

**Response**:
```json
{
  "status": "success",
  "drive_link": "https://drive.google.com/file/d/abc123/view",
  "file_id": "abc123",
  "file_name": "My Presentation.pptx"
}
```

### 🆕 Direct Export to Google Drive

**Endpoint**: `POST /export-to-drive`

**✨ NEW FEATURE**: Export PPTX bytes directly to Google Drive without storing files on server.

**Request Body**:
```json
{
  "pptx_bytes": "UEsDBBQAAAAIAMgK...base64-encoded-pptx-data",
  "access_token": "ya29.a0AfH6SMC...",
  "folder_id": "optional-drive-folder-id",
  "file_name": "Direct Export Presentation.pptx"
}
```

**Response**:
```json
{
  "status": "success",
  "drive_link": "https://drive.google.com/file/d/xyz789/view",
  "file_name": "Direct Export Presentation.pptx"
}
```

**Frontend Integration Example**:
```javascript
// 1. Generate presentation and get bytes
const response = await fetch('/generate-presentation', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({prompt: 'AI in healthcare', num_slides: 5})
});

// 2. Convert response to base64
const pptxBytes = await response.arrayBuffer();
const base64 = btoa(String.fromCharCode(...new Uint8Array(pptxBytes)));

// 3. Export directly to Drive
const exportResponse = await fetch('/export-to-drive', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    pptx_bytes: base64,
    access_token: 'user-access-token',
    file_name: 'AI Healthcare.pptx'
  })
});
```

### Additional Drive Operations

**List User's Folders**:
```bash
curl "http://localhost:8000/drive/folders?access_token=ya29.a0AfH6SMC..."
```

**Create New Folder**:
```bash
curl -X POST "http://localhost:8000/drive/create-folder?access_token=ya29.a0AfH6SMC...&folder_name=Presentations"
```

### Complete Google Drive Workflow Example

```bash
# METHOD 1: Traditional workflow (using presentation_id)
# 1. Generate presentation and save presentation_id from headers
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "AI in healthcare", "num_slides": 5}' \
  -D headers.txt \
  --output "temp.pptx"

PRESENTATION_ID=$(grep "X-Presentation-ID" headers.txt | cut -d' ' -f2 | tr -d '\r')

# 2. Get Google login URL
AUTH_RESPONSE=$(curl "http://localhost:8000/auth/google")
echo "Visit this URL to login: $(echo $AUTH_RESPONSE | jq -r '.redirect_url')"

# 3. After user login, upload using presentation_id
curl -X POST "http://localhost:8000/upload-to-drive" \
  -H "Content-Type: application/json" \
  -d '{
    "presentation_id": "'$PRESENTATION_ID'",
    "access_token": "your-access-token-here",
    "file_name": "AI Healthcare.pptx"
  }'

# METHOD 2: Direct export (recommended for frontends)
# 1. Generate presentation
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "AI in healthcare", "num_slides": 5}' \
  --output "presentation.pptx"

# 2. Convert to base64 and export directly
BASE64_DATA=$(base64 -w 0 presentation.pptx)
curl -X POST "http://localhost:8000/export-to-drive" \
  -H "Content-Type: application/json" \
  -d '{
    "pptx_bytes": "'$BASE64_DATA'",
    "access_token": "your-access-token-here",
    "file_name": "Direct Export.pptx"
  }'
```

## 📝 Draft Management Endpoints

The API now includes draft management functionality that allows users to save, retrieve, and manage presentation drafts using email as the identifier.

### Database Setup

Before using draft endpoints, ensure MySQL is set up:

```sql
-- Create database
CREATE DATABASE auto_slide_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Configure .env file with your MySQL credentials:
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=yourpassword
DB_NAME=auto_slide_db
DB_PORT=3306
```

### Save Draft

Save or update a draft for a user:

```bash
curl -X POST "http://localhost:8000/api/draft" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@gmail.com",
    "content": "Xin chào\n- Ý tưởng chính 1\n- Ý tưởng chính 2\n- Kết luận"
  }'
```

**Response**:
```json
{
  "status": "success",
  "message": "Draft saved successfully"
}
```

### Retrieve Draft

Get a saved draft by email:

```bash
curl "http://localhost:8000/api/draft?email=user@gmail.com"
```

**Response**:
```json
{
  "email": "user@gmail.com",
  "content": "Xin chào\n- Ý tưởng chính 1\n- Ý tưởng chính 2\n- Kết luận",
  "created_at": "2025-09-10T10:30:00Z",
  "updated_at": "2025-09-10T15:45:00Z"
}
```

If no draft exists:
```json
{
  "email": "user@gmail.com",
  "content": "",
  "created_at": "",
  "updated_at": ""
}
```

### Delete Draft

Remove a draft:

```bash
curl -X DELETE "http://localhost:8000/api/draft?email=user@gmail.com"
```

**Response**:
```json
{
  "status": "success",
  "message": "Draft deleted successfully"
}
```

### Debug Drafts

View all stored drafts (for development):

```bash
curl "http://localhost:8000/debug/drafts"
```

**Features**:
- 📧 **Email-based storage**: Each user identified by email address
- 🔄 **Automatic upsert**: Insert new or update existing drafts seamlessly
- 🕒 **Timestamp tracking**: Automatic created_at and updated_at timestamps
- 🛡️ **SQL injection protection**: Parameterized queries for security
- 📊 **UTF-8 support**: Full Unicode support for international content

## 🏗️ Project Structure

```
auto_slide_generator/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── schemas.py           # Pydantic models and validation
│   ├── services/
│   │   ├── ai_generator.py  # AI content generation (Gemini/OpenAI)
│   │   ├── pptx_builder.py  # PowerPoint presentation builder
│   │   ├── image_handler.py # Image fetching and processing
│   │   ├── validator.py     # Content validation and cleanup
│   │   ├── refine_outline.py # User outline processing
│   │   ├── google_auth.py   # Google OAuth2 authentication
│   │   ├── drive_uploader.py # Google Drive upload service
│   │   └── draft_service.py # Draft management with MySQL
│   └── utils/
│       └── file_utils.py    # File management utilities
├── templates/
│   └── themes.py           # Presentation themes and styling
├── samples/
│   └── *.json             # Example presentation structures
├── slides/                 # Generated presentation files
├── .env.example           # Environment variables template
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## 🎨 Layout Types

### Hero Layout
- Large title with subtitle
- Image on left, content on right
- Perfect for introduction slides

### Grid Layout
- 2-4 cards in responsive grid
- Icons, titles, and bullet points
- Great for features, benefits, comparisons

### Process Layout
- Sequential step-by-step flow
- Numbered cards with connecting arrows
- Ideal for workflows, timelines

### Title Only
- Clean title slide
- Optional subtitle
- Perfect for section dividers

## 🧪 Testing

### Health Check
```bash
curl http://localhost:8000/health
```

### Test Google OAuth Flow
```bash
# 1. Get login URL
curl http://localhost:8000/auth/google

# 2. Visit the returned URL in browser to get authorization code
# 3. Test callback (replace with actual code and state)
curl "http://localhost:8000/auth/google/callback?code=AUTHORIZATION_CODE&state=STATE_TOKEN"
```

### Test Drive Integration
```bash
# List available themes
curl http://localhost:8000/themes

# Generate presentation and get presentation_id
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Test presentation", "num_slides": 3}'

# Upload to Drive (after getting access_token from OAuth)
curl -X POST "http://localhost:8000/upload-to-drive" \
  -H "Content-Type: application/json" \
  -d '{
    "presentation_id": "PRESENTATION_ID_FROM_ABOVE",
    "access_token": "ACCESS_TOKEN_FROM_OAUTH",
    "file_name": "Test Presentation.pptx"
  }'
```

### Validate Outline
```bash
curl -X POST "http://localhost:8000/validate-outline" \
  -H "Content-Type: application/json" \
  -d @samples/sample_outline.json
```

### Manual Cleanup
```bash
curl -X DELETE "http://localhost:8000/cleanup"
```

## 🔒 Security Features

- Input validation and sanitization
- File path validation
- Manual cleanup of old files (auto-cleanup disabled by default)
- Content length limits
- Safe file handling

## 🚀 Deployment

### Local Development
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker (Optional)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 📝 Content Guidelines

### Best Prompts
- Be specific about the topic and audience
- Mention desired number of slides
- Include context about presentation purpose

**Good**: "Create a 6-slide business presentation about digital marketing strategies for small businesses"

**Avoid**: "Make slides about marketing"

### Content Optimization
- Bullet points are automatically limited to 50 characters
- Slide titles are limited to 150 characters
- Images are automatically fetched and resized
- Text overflow is prevented with auto-fitting

## 🐛 Troubleshooting

### Common Issues

**"No valid slides found"**
- Check your prompt for clarity
- Ensure API keys are valid
- Try with fewer slides

**"Image fetch failed"**
- Verify Unsplash API key
- Check internet connection
- Images will fallback to placeholders

**"File not found"**
- Check file permissions
- Ensure slides directory exists
- Files auto-cleanup after 24 hours

### Logs
Check logs for detailed error information:
```bash
tail -f logs/app.log  # If logging to file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Inspired by Gamma.app's beautiful presentation design
- Built with FastAPI, python-pptx, and modern Python tools
- AI powered by Google Gemini and OpenAI APIs
- Images provided by Unsplash API

## 📧 Support

For issues and questions:
- Check the [documentation](http://localhost:8000/docs)
- Review the health endpoint: http://localhost:8000/health
- Check logs for error details

---

**Made with ❤️ for creating beautiful presentations effortlessly**
