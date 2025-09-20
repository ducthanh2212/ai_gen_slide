# 🚀 Cập nhật tính năng mới - PPTX Bytes và Export to Google Drive

## 📋 Tóm tắt các thay đổi

### 1. **Cập nhật API hiện có - Trả về PPTX bytes**

#### Endpoint: `POST /generate-presentation`
- **Thay đổi**: Thay vì trả về JSON với download URL, giờ trả về **StreamingResponse** với PPTX bytes
- **Response type**: `application/vnd.openxmlformats-officedocument.presentationml.presentation`
- **Headers**: 
  - `Content-Disposition: inline; filename=presentation_xxx.pptx`
  - `X-Presentation-ID: uuid` (để frontend có thể lưu ID cho việc export)

#### Endpoint: `POST /generate-from-outline`  
- **Thay đổi**: Tương tự như trên, trả về PPTX bytes thay vì JSON

### 2. **Tính năng mới - Export to Google Drive**

#### Endpoint: `POST /export-to-drive`
- **Input**: 
  ```json
  {
    "pptx_bytes": "base64_encoded_pptx_data",
    "access_token": "google_access_token", 
    "folder_id": "optional_drive_folder_id",
    "file_name": "optional_filename.pptx"
  }
  ```
- **Output**:
  ```json
  {
    "status": "success",
    "drive_link": "https://drive.google.com/file/d/{file_id}/view"
  }
  ```

## 🔧 Thay đổi kỹ thuật

### 1. **app/services/pptx_builder.py**
- `build_pptx()` mặc định trả về `BytesIO` stream (thay vì file path)
- Thêm parameter `save_to_file=False` nếu muốn lưu file
- Luôn tạo presentation trong memory trước

### 2. **app/schemas.py**
- Thêm `ExportInput` schema cho export endpoint
- Hỗ trợ base64 encoding cho PPTX bytes

### 3. **app/services/drive_uploader.py**
- Thêm function `export_to_drive()` để upload trực tiếp từ BytesIO stream
- Hỗ trợ upload với `MediaIoBaseUpload`

### 4. **app/main.py**
- Cập nhật 2 endpoints generation để trả về `StreamingResponse`
- Thêm endpoint `/export-to-drive`
- Import thêm `StreamingResponse`, `base64`

## 🧪 Test kết quả

```bash
# Test compilation
py -m py_compile app/main.py
py -m py_compile app/services/pptx_builder.py  
py -m py_compile app/schemas.py
py -m py_compile app/services/drive_uploader.py

# Test import toàn bộ app
py -c "from app.main import app; print('✅ Import thành công!')"

# Test tính năng mới
py test_new_features.py
```

## 📖 Cách sử dụng cho Frontend

### 1. **Tạo presentation và nhận bytes**
```javascript
// Gọi API tạo presentation
const response = await fetch('/generate-presentation', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    prompt: "AI and Machine Learning",
    num_slides: 5,
    theme: "modern-blue"
  })
});

// Nhận presentation ID từ header
const presentationId = response.headers.get('X-Presentation-ID');

// Nhận PPTX bytes để preview
const pptxBlob = await response.blob();

// Có thể sử dụng pptxjs hoặc Office Viewer để preview
```

### 2. **Export to Google Drive**
```javascript
// Convert blob to base64
const arrayBuffer = await pptxBlob.arrayBuffer();
const base64String = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)));

// Export to Drive
const exportResponse = await fetch('/export-to-drive', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    pptx_bytes: base64String,
    access_token: userAccessToken,
    folder_id: optionalFolderId,
    file_name: "My Presentation.pptx"
  })
});

const result = await exportResponse.json();
console.log('Drive link:', result.drive_link);
```

## ✅ Lợi ích

1. **Frontend linh hoạt hơn**: Có thể preview PPTX ngay mà không cần download
2. **Tích hợp Google Drive trực tiếp**: Không cần lưu file trung gian
3. **Hiệu suất tốt hơn**: Sử dụng StreamingResponse cho file lớn
4. **Bảo mật tốt hơn**: Không lưu file tạm trên server

## 🔄 Tương thích ngược

- API cũ vẫn hoạt động thông qua `/upload-to-drive` endpoint
- Có thể bật `save_to_file=True` trong `build_pptx()` nếu cần
- Cấu trúc project không thay đổi
