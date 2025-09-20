# 🤖 Gemini API Prompts Documentation

Tài liệu này mô tả chi tiết các prompt được sử dụng khi gọi Gemini API cho 2 endpoints chính của hệ thống.

## 📊 Tổng quan

| **API Endpoint** | **Function** | **Prompt Count** | **Mục đích** |
|------------------|--------------|------------------|--------------|
| `/generate-presentation` | `create_simple_prompt()` | 1 prompt | Tạo presentation từ text prompt |
| `/generate-from-outline` | `convert_text_to_json()` + `refine_outline_with_ai()` | 2 prompts | Chuyển đổi và tinh chỉnh outline |

---

## 🎯 API 1: `/generate-presentation`

### **Function:** `create_simple_prompt()`
### **File:** `app/services/ai_generator.py`

### **Template Prompt:**

```
BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. Tạo JSON hoàn hảo cho bài thuyết trình "{prompt}".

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

JSON OUTPUT:
```

### **Giải thích các biến:**

| **Biến** | **Kiểu dữ liệu** | **Mô tả** | **Ví dụ** |
|----------|------------------|-----------|-----------|
| `{prompt}` | `str` | Chủ đề của presentation do user nhập | `"Học Python cơ bản"` |
| `{num_slides}` | `int` | Số lượng slide cần tạo (2-20) | `5` |
| `{theme}` | `str` | Tên theme màu sắc | `"modern-blue"` |
| `{reference_json}` | `str` | JSON template mẫu từ random sample | Template có cấu trúc JSON hoàn chỉnh |
| `{additional_requirements}` | `str` | Yêu cầu bổ sung từ `additional_info` | `"\n\nTHÔNG TIN BỔ SUNG:\nDành cho trẻ em..."` |

### **Chi tiết `{additional_requirements}`:**

Được tạo từ `additional_info` parameter:
```python
additional_requirements = ""
if additional_info and additional_info.strip():
    additional_requirements = f"""

THÔNG TIN BỔ SUNG:
{additional_info.strip()}
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tạo nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp"""
```

### **Ví dụ prompt hoàn chỉnh:**

**Input parameters:**
- `prompt`: `"Tiết kiệm năng lượng"`
- `num_slides`: `3`
- `theme`: `"vibrant-green"`
- `additional_info`: `"Dành cho học sinh tiểu học, ngôn ngữ đơn giản"`

**Prompt thực tế gửi đến Gemini:**
```
BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. Tạo JSON hoàn hảo cho bài thuyết trình "Tiết kiệm năng lượng".

TEMPLATE CHUẨN:
{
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
          "bullet_points": ["Giảm chi phí sinh hoạt", "Bảo vệ môi trường"],
          "image_keywords": "energy saving environment",
          "icon": "⚡"
        }
      ]
    }
  ]
}

YÊU CẦU:
- Chủ đề: "Tiết kiệm năng lượng"
- Số slides: 3
- Theme: "vibrant-green"
- JSON format hoàn hảo

QUY TẮC JSON:
1. CHỈ trả về JSON, không text khác
2. Đảm bảo có dấu phẩy giữa các object
3. Không dấu phẩy cuối trước {} hoặc []
4. Layout: hero, grid, title_only, process
5. Mỗi card 2-4 bullet_points
6. Bullet points max 50 ký tự

THÔNG TIN BỔ SUNG:
Dành cho học sinh tiểu học, ngôn ngữ đơn giản
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tạo nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp

JSON OUTPUT:
```

---

## 🔄 API 2: `/generate-from-outline`

Endpoint này sử dụng **2 prompts tuần tự** để xử lý outline của user.

---

### **Prompt 1: `convert_text_to_json()`**
### **File:** `app/services/refine_outline.py`

### **Template Prompt:**

```
BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. NHIỆM VỤ: Chuyển đổi outline text thành JSON hoàn hảo 100% KHÔNG LỖI.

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

CHỈ TRẢ VỀ JSON HỢP LỆ:
```

### **Giải thích các biến:**

| **Biến** | **Kiểu dữ liệu** | **Mô tả** | **Ví dụ** |
|----------|------------------|-----------|-----------|
| `{outline_text}` | `str` | Text outline từ user | `"Slide 1: Giới thiệu
- Chào mừng
Slide 2: Nội dung"` |
| `{num_slides}` | `int` | Số slide mong muốn | `4` |
| `{theme}` | `str` | Theme màu sắc | `"modern-purple"` |
| `{additional_requirements}` | `str` | Yêu cầu từ `additional_info` | `"

THÔNG TIN BỔ SUNG:
Dành cho doanh nhân..."` |
```

YÊU CẦU KẾT QUẢ:
- Chuyển đổi thành JSON với cấu trúc chính xác như sau:
{
  "title": "Tiêu đề bài thuyết trình",
  "theme": "{theme}",
  "slides": [
    {
      "title": "Tiêu đề slide",
      "layout": "hero|grid|process|title_only|comparison|timeline",
      "subtitle": "Phụ đề tùy chọn",
      "cards": [
        {
          "title": "Tiêu đề thẻ",
          "bullet_points": ["Điểm 1", "Điểm 2"],
          "image_keywords": "từ khóa cho hình ảnh",
          "icon": "🚀"
        }
      ]
    }
  ]
}

QUY TẮC:
- Phải có chính xác {num_slides} slides
- Sử dụng layout phù hợp: hero cho giới thiệu/kết luận, grid cho nhiều điểm, process cho các bước
- Mỗi thẻ nên có tối đa 2-4 bullet points
- Bao gồm từ khóa hình ảnh và biểu tượng phù hợp
- Giữ nguyên ý nghĩa gốc nhưng cấu trúc hợp lý
- CHỈ TRẢ VỀ JSON HỢP LỆ, không giải thích thêm
- NỘI DUNG HOÀN TOÀN BẰNG TIẾNG VIỆT
- JSON phải chuẩn format, không có dấu phẩy thừa hoặc syntax error
- Bullet points ngắn gọn, không quá 100 ký tự mỗi điểm{additional_requirements}

CHÚ Ý QUAN TRỌNG: Đảm bảo JSON format hoàn hảo!

KẾT QUẢ JSON:
```

### **Giải thích các biến:**

| **Biến** | **Kiểu dữ liệu** | **Mô tả** | **Ví dụ** |
|----------|------------------|-----------|-----------|
| `{outline_text}` | `str` | Text outline từ user | `"Slide 1: Giới thiệu\n- Chào mừng\nSlide 2: Nội dung"` |
| `{num_slides}` | `int` | Số slide mong muốn | `4` |
| `{theme}` | `str` | Theme màu sắc | `"modern-purple"` |
| `{additional_requirements}` | `str` | Yêu cầu từ `additional_info` | `"\n\nTHÔNG TIN BỔ SUNG:\nDành cho doanh nhân..."` |

---

### **Prompt 2: `refine_outline_with_ai()`**
### **File:** `app/services/refine_outline.py`

### **Template Prompt:**

```
BẠN LÀ JSON REFINER CHUYÊN NGHIỆP. NHIỆM VỤ: Tinh chỉnh JSON để có chính xác {num_slides} slides KHÔNG LỖI SYNTAX.

OUTLINE HIỆN TẠI ({current_slides} slides):
{outline_json}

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

CHỈ TRẢ VỀ JSON HỢP LỆ:
```

### **Giải thích các biến:**

| **Biến** | **Kiểu dữ liệu** | **Mô tả** | **Ví dụ** |
|----------|------------------|-----------|-----------|
| `{outline_json}` | `str` | JSON outline đã convert từ prompt 1 | JSON string hoàn chỉnh |
| `{current_slides}` | `int` | Số slide hiện tại trong outline | `2` |
| `{num_slides}` | `int` | Số slide target | `4` |
| `{theme}` | `str` | Theme màu sắc | `"elegant-gray"` |
| `{inspiration_text}` | `str` | Sample templates để tham khảo style | Text mô tả 1-2 samples |
| `{additional_requirements}` | `str` | Yêu cầu từ `additional_info` | Cùng format như prompt 1 |

### **Chi tiết `{inspiration_text}`:**

Được tạo từ random samples:
```python
inspiration_text = "\n\nCẢM HỨNG PHONG CÁCH (tham khảo cho layout và thẩm mỹ):\n"
for i, sample in enumerate(sample_inspirations, 1):
    sample_file = sample.get('_sample_file', f'sample_{i}')
    inspiration_text += f"\nMẫu {i} ({sample_file}):\n"
    inspiration_text += f"- Tiêu đề: {sample.get('title', 'N/A')}\n"
    inspiration_text += f"- Theme: {sample.get('theme', 'N/A')}\n"
    inspiration_text += f"- Số slides: {len(sample.get('slides', []))}\n"
    inspiration_text += f"- Layout đa dạng: {', '.join(set(slide.get('layout', '') for slide in sample.get('slides', [])))}\n"
```

---

## 🔍 **Ví dụ hoàn chỉnh cho `/generate-from-outline`**

### **Input từ user:**
```json
{
  "outline": "Slide 1: Giới thiệu Python\n- Lịch sử\n- Ưu điểm\nSlide 2: Cú pháp cơ bản\n- Biến\n- Hàm",
  "num_slides": 3,
  "theme": "modern-blue",
  "additional_info": "Dành cho sinh viên đại học, có ví dụ code"
}
```

### **Prompt 1 gửi đến Gemini:**
```
BẠN LÀ JSON GENERATOR CHUYÊN NGHIỆP. NHIỆM VỤ: Chuyển đổi outline text thành JSON hoàn hảo 100% KHÔNG LỖI.

OUTLINE ĐẦU VÀO:
Slide 1: Giới thiệu Python
- Lịch sử
- Ưu điểm
Slide 2: Cú pháp cơ bản
- Biến
- Hàm

YÊU CẦU TUYỆT ĐỐI:
- Tạo chính xác 3 slides
- Theme: "modern-blue"
- JSON chuẩn, không syntax error
- KHÔNG thêm text giải thích nào khác

JSON TEMPLATE CHÍNH XÁC:
{
  "title": "Tên bài thuyết trình",
  "theme": "modern-blue",
  "slides": [
    {
      "title": "Tên slide 1",
      "layout": "hero",
      "cards": [...]
    }
  ]
}

RULES TUYỆT ĐỐI:
1. CHỈ trả về JSON, KHÔNG có text khác
2-7. [... rest of rules ...]

THÔNG TIN BỔ SUNG:
Dành cho sinh viên đại học, có ví dụ code
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tạo nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp

CHỈ TRẢ VỀ JSON HỢP LỆ:
```

### **Response từ Prompt 1:**
```json
{
  "title": "Học Python Cơ Bản",
  "theme": "modern-blue",
  "slides": [
    {
      "title": "Giới thiệu Python",
      "layout": "hero",
      "cards": [...]
    },
    {
      "title": "Cú pháp cơ bản", 
      "layout": "grid",
      "cards": [...]
    }
  ]
}
```

### **Prompt 2 gửi đến Gemini:**
```
BẠN LÀ JSON REFINER CHUYÊN NGHIỆP. NHIỆM VỤ: Tinh chỉnh JSON để có chính xác 3 slides KHÔNG LỖI SYNTAX.

OUTLINE HIỆN TẠI (2 slides):
{JSON từ prompt 1}

YÊU CẦU TUYỆT ĐỐI:
- MỤC TIÊU: Chính xác 3 slides
- Theme: "modern-blue"
- Giữ nguyên ý nghĩa gốc
- JSON format hoàn hảo 100%
- KHÔNG thêm text giải thích

CẢM HỨNG PHONG CÁCH (tham khảo cho layout và thẩm mỹ):
Mẫu 1 (outline2.json):
- Tiêu đề: Presentation Title
- Theme: modern-blue
- Số slides: 5
- Layout đa dạng: hero, grid, process

HƯỚNG DẪN ĐIỀU CHỈNH:
- Nếu hiện tại < 3: Thêm slides bằng cách chia nhỏ nội dung
- Nếu hiện tại > 3: Gộp slides liên quan
- Nếu hiện tại = 3: Cải thiện nội dung

TEMPLATE JSON CHÍNH XÁC:
{... template ...}

RULES TUYỆT ĐỐI:
1-5. [... rules ...]

THÔNG TIN BỔ SUNG:
Dành cho sinh viên đại học, có ví dụ code
- Hãy tuân thủ nghiêm ngặt những yêu cầu trên khi tinh chỉnh nội dung
- Điều chỉnh ngôn ngữ, độ phức tạp và ví dụ cho phù hợp

CHỈ TRẢ VỀ JSON HỢP LỆ:
```

---

## 📋 **Tổng kết Flow**

### **`/generate-presentation`:**
1. User → `prompt`, `num_slides`, `theme`, `additional_info`
2. System → 1 prompt → Gemini API
3. Gemini → JSON response
4. System → tạo PPTX

### **`/generate-from-outline`:**
1. User → `outline`, `num_slides`, `theme`, `additional_info`
2. System → prompt 1 (convert) → Gemini API
3. Gemini → JSON response 1
4. System → prompt 2 (refine) + samples → Gemini API  
5. Gemini → JSON response 2 (final)
6. System → tạo PPTX

---

## 🎛️ **Configuration**

### **Gemini API Settings:**
```python
generation_config=genai.types.GenerationConfig(
    temperature=0.7,        # Độ sáng tạo
    max_output_tokens=5000, # Giới hạn output
    top_p=0.9,             # Nucleus sampling
    top_k=40               # Top-k sampling
)
```

### **JSON Cleaning Process:**
1. Remove markdown code blocks (`​```json`, `​````)
2. Fix escaped quotes (`\"` → `"`)
3. Remove newlines and extra spaces
4. Parse and validate JSON structure

---

**📅 Last Updated:** September 9, 2025  
**📝 Maintained by:** Auto Slide Generator Team

## 🔄 **Các thay đổi gần đây:**

### **September 9, 2025:**
- ✅ Cập nhật prompt templates theo code mới nhất trong `ai_generator.py` và `refine_outline.py`
- ✅ Sửa prompt `create_simple_prompt()` thành format ngắn gọn, tập trung vào JSON generation
- ✅ Cập nhật prompt `convert_text_to_json()` với rules tuyệt đối và template chính xác
- ✅ Cập nhật prompt `refine_outline_with_ai()` với logic điều chỉnh số slides rõ ràng
- ✅ Thêm biến `{current_slides}` trong documentation
- ✅ Cập nhật ví dụ để phản ánh prompt templates mới
