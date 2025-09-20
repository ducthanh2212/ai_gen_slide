# Auto Slide Generator - API Documentation

## Tổng Quan
Auto Slide Generator là một API backend mạnh mẽ được xây dựng bằng FastAPI để tạo ra các bài thuyết trình PowerPoint đẹp mắt từ text prompts, lấy cảm hứng từ thiết kế của Gamma.app.

**Base URL**: `ht### 2.3. GET `/presentation/{filename}` - Download Presentation ⚠️ **LEGACY**
**Mô tả**: Tải xuống file presentation đã được tạo trước đó (Legacy endpoint)

**⚠️ Deprecated**: Nên sử dụng `/export-pptx/{presentation_id}` thay thế

**Path Parameters**:
- `filename`: **Bắt buộc** - Tên file presentation (ví dụ: `presentation_abc123.pptx`)

**Response**: File PPTX để download

**Mã lỗi**:
- `404`: File không tồn tại hoặc đã bị xóa
- `400`: Tên file không hợp lệ

**Curl Example**:
```bash
# Legacy method (not recommended)
curl -X GET "http://localhost:8000/presentation/presentation_abc123.pptx" \
  --output "downloaded_presentation.pptx"
```

---

## 🚀 New Cache & Export APIs ⭐ **NEW ENDPOINTS**

### 2.4. POST `/refresh-ttl` - Refresh Cache TTL

**API Documentation**: `http://localhost:8000/docs` (Swagger UI)

## 🆕 Major Update: Preview Mode with Cached PPTX
**Important Changes**:
- Presentation generation APIs now return JSON outline for frontend rendering
- PPTX bytes are cached in Redis/memory with 15-minute TTL
- New endpoints for TTL refresh and PPTX export
- Better separation between preview and export functionality

## ⚙️ Configuration Requirements
**Redis Setup (Optional but Recommended)**:
```env
# .env file
REDIS_URL=redis://localhost:6379/0
```

**Fallback Behavior**:
- If Redis not configured → falls back to in-memory cache
- If Redis connection fails → automatic fallback with warning logs
- Cache TTL: 15 minutes (900 seconds) for both Redis and memory

**Dependencies**:
```bash
pip install aioredis==2.0.1
```

---

## 🔧 API Endpoints

### 1. Health Check & Configuration

#### 1.1. GET `/` - Root Endpoint
**Mô tả**: Endpoint gốc cung cấp thông tin về API

**Request**: Không cần parameters

**Response**:
```json
{
  "message": "Auto Slide Generator API",
  "version": "1.0.0",
  "status": "running",
  "documentation": "/docs"
}
```

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/"
```

---

#### 1.2. GET `/health` - Health Check
**Mô tả**: Kiểm tra tình trạng hoạt động của API

**Request**: Không cần parameters

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "version": "1.0.0",
  "uptime": 3600
}
```

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/health"
```

---

#### 1.3. GET `/themes` - Available Themes
**Mô tả**: Lấy danh sách các theme có sẵn cho presentation

**Request**: Không cần parameters

**Response**:
```json
{
  "themes": [
    "modern-blue",
    "elegant-gray", 
    "vibrant-green",
    "warm-orange",
    "deep-purple"
  ],
  "default": "modern-blue"
}
```

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/themes"
```

---

## 📊 Presentation Generation APIs

### 2.1. POST `/generate-presentation` - Tạo Presentation Preview từ Prompt ⭐ **UPDATED**
**Mô tả**: Tạo outline JSON cho bài thuyết trình từ text prompt sử dụng AI (Gemini API). **Trả về JSON outline để frontend render, PPTX bytes được cache với TTL 15 phút.**

**Request Body**:
```json
{
  "prompt": "string",           // Mô tả bài thuyết trình (10-500 ký tự)
  "num_slides": 5,              // Số slide (2-20, mặc định: 5)
  "theme": "modern-blue",       // Theme name (mặc định: "modern-blue") 
  "additional_info": "string"   // Thông tin bổ sung (tùy chọn, tối đa 300 ký tự)
}
```

**Response**: JSON Preview Response
```json
{
  "status": "success",
  "outline": {
    "title": "string",
    "theme": "string", 
    "slides": [
      {
        "title": "string",
        "layout": "hero|grid|process|title_only",
        "cards": [
          {
            "title": "string",
            "bullet_points": ["string"],
            "image_keywords": "string",
            "icon": "string"
          }
        ],
        "subtitle": "string",
        "background_color": "#hex"
      }
    ]
  },
  "presentation_id": "uuid-string"
}
```

**Mã lỗi**:
- `400`: Request body không hợp lệ, prompt quá ngắn/dài
- `500`: Lỗi tạo presentation hoặc AI service

**Curl Example**:
```bash
# Tạo presentation preview
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Tạo bài thuyết trình về lợi ích của năng lượng tái tạo",
    "num_slides": 6,
    "theme": "vibrant-green",
    "additional_info": "Dành cho học sinh trung học, dễ hiểu, có ví dụ thực tế"
  }'

# Response sẽ là JSON outline với presentation_id để export sau
```

**⚡ Cache Information**:
- PPTX bytes được cache với TTL 15 phút (900 seconds)
- Sử dụng Redis nếu được cấu hình, fallback to in-memory
- presentation_id dùng để export PPTX hoặc upload lên Drive

---

### 2.2. POST `/generate-from-outline` - Tạo Presentation Preview từ Outline ⭐ **UPDATED**
**Mô tả**: Tạo outline JSON cho bài thuyết trình từ outline có sẵn (text hoặc JSON). **Trả về JSON outline để frontend render, PPTX bytes được cache với TTL 15 phút.**

**Request Body**:
```json
{
  "outline": "string hoặc object",  // Outline dạng text hoặc JSON
  "num_slides": 5,                  // Số slide mong muốn (1-20)
  "theme": "modern-blue",           // Theme name
  "additional_info": "string"       // Thông tin bổ sung (tùy chọn)
}
```

**Response**: JSON Preview Response (giống `/generate-presentation`)
```json
{
  "status": "success",
  "outline": {
    "title": "string",
    "theme": "string", 
    "slides": [
      {
        "title": "string",
        "layout": "hero|grid|process|title_only",
        "cards": [
          {
            "title": "string",
            "bullet_points": ["string"],
            "image_keywords": "string",
            "icon": "string"
          }
        ],
        "subtitle": "string",
        "background_color": "#hex"
      }
    ]
  },
  "presentation_id": "uuid-string"
}
```

**Giải thích các trường**:
- `outline`: **Bắt buộc** - Có thể là:
  - **String**: Outline dạng text tự do (VD: "Slide 1: Giới thiệu\n- Chào mừng\n- Agenda")
  - **Object**: JSON outline có cấu trúc (xem ví dụ dưới)
- `num_slides`: Số slide cuối cùng mong muốn (hệ thống sẽ điều chỉnh outline cho phù hợp)
- `theme`: Theme để styling
- `additional_info`: Hướng dẫn thêm về đối tượng, tone, requirements

**Ví dụ Outline JSON**:
```json
{
  "outline": {
    "title": "Bài Thuyết Trình Của Tôi",
    "slides": [
      {
        "title": "Giới Thiệu",
        "layout": "hero",
        "cards": [
          {
            "title": "Chào Mừng", 
            "bullet_points": ["Điểm 1", "Điểm 2"]
          }
        ]
      }
    ]
  },
  "num_slides": 4,
  "theme": "elegant-gray"
}
```

**Mã lỗi**:
- `400`: Outline không hợp lệ, format sai
- `500`: Lỗi xử lý outline hoặc tạo presentation

**Curl Example**:
```bash
# Từ text outline - trả về JSON outline
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: Giới thiệu\n- Chào mừng\n- Mục tiêu\nSlide 2: Nội dung chính\n- Điểm quan trọng\n- Ví dụ",
    "num_slides": 4,
    "theme": "warm-orange",
    "additional_info": "Dành cho doanh nhân, tập trung hiệu quả kinh doanh"
  }'

# Response sẽ là JSON outline với presentation_id để export sau
```

**⚡ Cache Information**:
- PPTX bytes được cache với TTL 15 phút (900 seconds)
- Sử dụng Redis nếu được cấu hình, fallback to in-memory
- presentation_id dùng để export PPTX hoặc upload lên Drive

---

### 2.3. GET `/presentation/{filename}` - Download Presentation
**Mô tả**: Tải xuống file presentation đã được tạo trước đó

**Path Parameters**:
- `filename`: **Bắt buộc** - Tên file presentation (ví dụ: `presentation_abc123.pptx`)

**Response**: File PPTX để download

**Mã lỗi**:
- `404`: File không tồn tại hoặc đã bị xóa
- `400`: Tên file không hợp lệ

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/presentation/presentation_abc123.pptx" \
  --output "downloaded_presentation.pptx"
```

---

## � New Cache & Export APIs ⭐ **NEW ENDPOINTS**

### 2.3. POST `/refresh-ttl` - Refresh Cache TTL
**Mô tả**: Gia hạn thời gian cache cho presentation thêm 15 phút

**Request Body**:
```json
{
  "presentation_id": "uuid-string"  // Presentation ID từ generate APIs
}
```

**Response**:
```json
{
  "status": "success",
  "message": "TTL refreshed"
}
```

**Mã lỗi**:
- `400`: Presentation ID không hợp lệ (not UUID format)
- `404`: Presentation không tồn tại hoặc đã hết hạn
- `500`: Lỗi hệ thống

**Curl Example**:
```bash
curl -X POST "http://localhost:8000/refresh-ttl" \
  -H "Content-Type: application/json" \
  -d '{
    "presentation_id": "123e4567-e89b-12d3-a456-426614174000"
  }'
```

---

### 2.5. GET `/export-pptx/{presentation_id}` - Export PPTX từ Cache ⭐ **RECOMMENDED**
**Mô tả**: Tải xuống file PPTX từ cache sử dụng presentation ID

**Path Parameters**:
- `presentation_id`: **Bắt buộc** - UUID của presentation từ generate APIs

**Response**: PPTX file download
- **Content-Type**: `application/vnd.openxmlformats-officedocument.presentationml.presentation`
- **Headers**: `Content-Disposition: attachment; filename=presentation_12345678.pptx`

**Mã lỗi**:
- `400`: Presentation ID không hợp lệ
- `404`: Presentation không tồn tại hoặc đã hết hạn
- `500`: Lỗi export

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/export-pptx/123e4567-e89b-12d3-a456-426614174000" \
  --output "my_presentation.pptx"
```

**⚡ Cache Benefits**:
- TTL được refresh tự động khi access
- Không cần tái tạo PPTX nếu trong cache
- Hỗ trợ Redis và in-memory fallback

**Complete Workflow Example**:
```bash
# 1. Generate presentation và get presentation_id
RESPONSE=$(curl -s -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Machine Learning Basics", "num_slides": 6}')

# 2. Extract presentation_id từ JSON response
PRES_ID=$(echo $RESPONSE | jq -r '.presentation_id')
echo "Presentation ID: $PRES_ID"

# 3. Export PPTX file
curl -X GET "http://localhost:8000/export-pptx/$PRES_ID" \
  --output "ml_presentation.pptx"

# 4. Optional: Refresh TTL nếu cần thêm thời gian
curl -X POST "http://localhost:8000/refresh-ttl" \
  -H "Content-Type: application/json" \
  -d "{\"presentation_id\": \"$PRES_ID\"}"
```

---

## 🔗 Google Drive Integration APIs

### 3.1. GET `/auth/google` - Khởi tạo Google OAuth
**Mô tả**: Tạo URL để user đăng nhập Google OAuth

**Request**: Không cần parameters

**Response**:
```json
{
  "redirect_url": "https://accounts.google.com/oauth2/auth?client_id=...",
  "state": "random-state-string"
}
```

**Giải thích response**:
- `redirect_url`: URL để redirect user đến trang đăng nhập Google
- `state`: Token bảo mật để verify callback

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/auth/google"
```

---

### 3.2. GET `/auth/google/callback` - Google OAuth Callback
**Mô tả**: Xử lý callback từ Google sau khi user đăng nhập

**Query Parameters**:
- `code`: **Bắt buộc** - Authorization code từ Google
- `state`: **Bắt buộc** - State token để verify

**Response**:
```json
{
  "access_token": "ya29.a0AfH6SMC...",
  "user_email": "user@gmail.com",
  "user_name": "John Doe",
  "expires_in": 3600,
  "instructions": {
    "next_step": "Use the access_token to upload presentations to Google Drive",
    "upload_endpoint": "/upload-to-drive",
    "test_endpoint": "/debug/tokens"
  }
}
```

**Giải thích response**:
- `access_token`: Token để truy cập Google Drive API
- `user_email`: Email của user đã đăng nhập
- `user_name`: Tên hiển thị của user
- `expires_in`: Thời gian hết hạn token (giây)

**Mã lỗi**:
- `400`: Code hoặc state không hợp lệ
- `500`: Lỗi xử lý OAuth với Google

**Curl Example**:
```bash
# Thường được gọi bởi Google, không cần manual curl
curl -X GET "http://localhost:8000/auth/google/callback?code=4/0AX4XfWh...&state=random-state"
```

---

### 3.3. POST `/upload-to-drive` - Upload Presentation từ Cache lên Drive ⭐ **UPDATED**
**Mô tả**: Upload presentation từ cache lên Google Drive bằng presentation ID

**Request Body**:
```json
{
  "presentation_id": "string",     // ID của presentation đã tạo
  "access_token": "string",        // Google access token
  "folder_id": "string",           // Google Drive folder ID (tùy chọn)
  "file_name": "string"            // Tên file (tùy chọn, mặc định: "presentation.pptx")
}
```

**Giải thích các trường**:
- `presentation_id`: **Bắt buộc** - UUID từ generate APIs response
- `access_token`: **Bắt buộc** - Token từ Google OAuth
- `folder_id`: ID của folder trên Google Drive (để null nếu upload vào root)
- `file_name`: Tên file trên Drive (tự động thêm .pptx nếu chưa có)

**Response**:
```json
{
  "status": "success",
  "drive_link": "https://drive.google.com/file/d/abc123/view",
  "file_id": "abc123",
  "file_name": "My Presentation.pptx"
}
```

**Mã lỗi**:
- `400`: Presentation ID không hợp lệ (not UUID format)
- `401`: Access token không hợp lệ hoặc hết hạn
- `404`: Presentation ID không tồn tại hoặc đã hết hạn cache
- `403`: Không đủ quyền truy cập Google Drive
- `500`: Lỗi upload lên Google Drive

**⚡ Cache Benefits**:
- Tự động refresh TTL khi upload
- Fallback to memory storage nếu cache miss
- Không cần lưu file vào disk

**Curl Example**:
```bash
# Workflow hoàn chỉnh: Generate -> Upload to Drive
# 1. Generate presentation
RESPONSE=$(curl -s -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "AI in Education", "num_slides": 5}')

PRES_ID=$(echo $RESPONSE | jq -r '.presentation_id')

# 2. Upload to Drive
curl -X POST "http://localhost:8000/upload-to-drive" \
  -H "Content-Type: application/json" \
  -d '{
    "presentation_id": "'$PRES_ID'",
    "access_token": "ya29.a0AfH6SMC...",
    "folder_id": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms",
    "file_name": "AI in Education Presentation.pptx"
  }'
```
---

### 3.4. POST `/export-to-drive` - Export PPTX Bytes trực tiếp lên Drive
**Mô tả**: Export PPTX bytes trực tiếp lên Google Drive mà không cần lưu file server

**Request Body**:
```json
{
  "pptx_bytes": "string",          // Base64 encoded PPTX data
  "access_token": "string",        // Google access token
  "folder_id": "string",           // Google Drive folder ID (tùy chọn)
  "file_name": "string"            // Tên file (tùy chọn)
}
```

**Giải thích các trường**:
- `pptx_bytes`: **Bắt buộc** - PPTX data được encode base64
- `access_token`: **Bắt buộc** - Google access token
- `folder_id`: ID folder trên Drive (tùy chọn)
- `file_name`: Tên file trên Drive (mặc định: "presentation.pptx")

**Response**:
```json
{
  "status": "success",
  "drive_link": "https://drive.google.com/file/d/xyz789/view",
  "file_name": "Direct Export Presentation.pptx"
}
```

**Mã lỗi**:
- `400`: PPTX bytes không hợp lệ (base64 sai format)
- `401`: Access token không hợp lệ
- `500`: Lỗi upload lên Google Drive

**Frontend Integration Example**:
```javascript
// 1. Generate presentation và lấy bytes
const response = await fetch('/generate-presentation', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({prompt: 'AI in healthcare', num_slides: 5})
});

// 2. Convert response thành base64
const pptxBytes = await response.arrayBuffer();
const base64 = btoa(String.fromCharCode(...new Uint8Array(pptxBytes)));

// 3. Export trực tiếp lên Drive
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

**Curl Example**:
```bash
# Tạo presentation và export luôn
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "AI trends", "num_slides": 4}' \
  --output "temp.pptx"

# Convert sang base64 và export
BASE64_DATA=$(base64 -w 0 temp.pptx)
curl -X POST "http://localhost:8000/export-to-drive" \
  -H "Content-Type: application/json" \
  -d '{
    "pptx_bytes": "'$BASE64_DATA'",
    "access_token": "ya29.a0AfH6SMC...",
    "file_name": "AI Trends Direct Export.pptx"
  }'
```

---

### 3.5. GET `/drive/folders` - Danh sách Google Drive Folders
**Mô tả**: Lấy danh sách folders của user trên Google Drive

**Query Parameters**:
- `access_token`: **Bắt buộc** - Google access token

**Response**:
```json
{
  "folders": [
    {
      "id": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms",
      "name": "Presentations",
      "created_time": "2024-01-01T00:00:00Z"
    }
  ]
}
```

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/drive/folders?access_token=ya29.a0AfH6SMC..."
```

---

### 3.6. POST `/drive/create-folder` - Tạo Google Drive Folder
**Mô tả**: Tạo folder mới trên Google Drive

**Query Parameters**:
- `access_token`: **Bắt buộc** - Google access token
- `folder_name`: **Bắt buộc** - Tên folder muốn tạo

**Response**:
```json
{
  "status": "success",
  "folder_id": "abc123",
  "folder_name": "Presentations",
  "folder_link": "https://drive.google.com/drive/folders/abc123"
}
```

**Curl Example**:
```bash
curl -X POST "http://localhost:8000/drive/create-folder?access_token=ya29.a0AfH6SMC...&folder_name=My%20Presentations"
```

---

## 📝 Draft Management APIs

### 4.1. POST `/api/draft` - Lưu Draft
**Mô tả**: Lưu nội dung draft cho user (theo email)

**Request Body**:
```json
{
  "email": "user@email.com",       // Email của user
  "content": "string"              // Nội dung draft
}
```

**Giải thích các trường**:
- `email`: **Bắt buộc** - Email hợp lệ làm identifier
- `content`: **Bắt buộc** - Nội dung draft cần lưu (không được rỗng)

**Response**:
```json
{
  "status": "success",
  "message": "Draft saved successfully",
  "email": "user@email.com",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

**Mã lỗi**:
- `400`: Email không hợp lệ hoặc content rỗng
- `500`: Lỗi lưu draft

**Curl Example**:
```bash
curl -X POST "http://localhost:8000/api/draft" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "content": "Presentation draft about renewable energy: 1. Introduction 2. Benefits 3. Implementation"
  }'
```

---

### 4.2. GET `/api/draft` - Lấy Draft
**Mô tả**: Lấy nội dung draft của user

**Query Parameters**:
- `email`: **Bắt buộc** - Email của user

**Response**:
```json
{
  "email": "user@email.com",
  "content": "Draft content here...",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T01:00:00Z"
}
```

**Mã lỗi**:
- `404`: Không tìm thấy draft cho email này
- `400`: Email không hợp lệ

**Curl Example**:
```bash
curl -X GET "http://localhost:8000/api/draft?email=john@example.com"
```

---

### 4.3. DELETE `/api/draft` - Xóa Draft
**Mô tả**: Xóa draft của user

**Query Parameters**:
- `email`: **Bắt buộc** - Email của user

**Response**:
```json
{
  "status": "success",
  "message": "Draft deleted successfully",
  "email": "user@email.com"
}
```

**Curl Example**:
```bash
curl -X DELETE "http://localhost:8000/api/draft?email=john@example.com"
```

---

## 🛠️ Development & Debug APIs

### 5.1. POST `/validate-outline` - Validate Outline
**Mô tả**: Validate cấu trúc outline presentation

**Request Body**: PresentationOutline JSON

**Response**:
```json
{
  "valid": true,
  "errors": [],
  "warnings": ["Warning messages if any"],
  "fixed_outline": { "outline đã được sửa nếu có lỗi nhỏ" }
}
```

---

### 5.2. DELETE `/cleanup` - Cleanup Old Files
**Mô tả**: Xóa các file presentation cũ

**Response**:
```json
{
  "status": "success",
  "message": "Cleaned up 5 old files"
}
```

---

### 5.3. GET `/debug/templates` - Debug Templates
**Mô tả**: Xem thông tin các templates có sẵn

**Response**: Thông tin chi tiết về templates

---

### 5.4. GET `/debug/random-template` - Random Template
**Mô tả**: Lấy một template ngẫu nhiên để test

**Response**: Template JSON structure

---

### 5.5. GET `/debug/tokens` - Debug Tokens
**Mô tả**: Kiểm tra tình trạng Google access tokens

**Query Parameters**:
- `access_token`: Google access token cần test

**Response**: Thông tin về token và user

---

### 5.6. GET `/debug/presentations` - Debug Presentations
**Mô tả**: Xem danh sách presentations đang lưu trong memory

**Response**: Danh sách presentation IDs và metadata

---

## 🔐 Authentication & Security

### Google OAuth Flow
1. **Bước 1**: Gọi `GET /auth/google` để lấy URL đăng nhập
2. **Bước 2**: Redirect user tới URL đó
3. **Bước 3**: User đăng nhập và Google callback về `/auth/google/callback`
4. **Bước 4**: Lấy `access_token` từ response
5. **Bước 5**: Sử dụng token cho các API Google Drive

### Error Codes
- **400**: Bad Request - Request không hợp lệ
- **401**: Unauthorized - Token không hợp lệ/hết hạn
- **403**: Forbidden - Không đủ quyền truy cập
- **404**: Not Found - Resource không tồn tại
- **500**: Internal Server Error - Lỗi server

---

## 💡 Best Practices

### 1. Sử dụng PPTX Bytes
```bash
# Thay vì lưu file rồi upload
curl "/generate-presentation" --output file.pptx
curl "/upload-to-drive" -d '{"presentation_id": "..."}'

# Nên sử dụng direct export
curl "/generate-presentation" --output file.pptx
BASE64_DATA=$(base64 -w 0 file.pptx)
curl "/export-to-drive" -d '{"pptx_bytes": "'$BASE64_DATA'"}'
```

### 2. Handle Errors
```javascript
try {
  const response = await fetch('/generate-presentation', {...});
  if (!response.ok) {
    const error = await response.json();
    console.error('API Error:', error.message);
  }
} catch (error) {
  console.error('Network Error:', error);
}
```

### 3. Token Management
- Lưu access_token và expires_in
- Refresh token khi cần thiết
- Handle 401 errors bằng cách redirect về OAuth

---

## 📞 Support

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **Health Check**: `http://localhost:8000/health`

---

*Document được tạo tự động cho Auto Slide Generator API v1.0.0*
