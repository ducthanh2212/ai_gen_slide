# Test API với Additional Info

## 🎯 API `/generate-presentation` với additional_info

### Ví dụ 1: Cho trẻ em
```bash
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Học về động vật hoang dã",
    "num_slides": 4,
    "theme": "modern-blue",
    "additional_info": "Dành cho trẻ em 5-8 tuổi, ngôn ngữ đơn giản, vui nhộn, không có nội dung đáng sợ"
  }'
```

### Ví dụ 2: Cho doanh nhân
```bash
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Chiến lược marketing digital",
    "num_slides": 5,
    "theme": "modern-purple",
    "additional_info": "Dành cho CEO và quản lý cấp cao, tập trung ROI, số liệu cụ thể, chuyên nghiệp"
  }'
```

## 🎯 API `/generate-from-outline` với additional_info

### Ví dụ 1: Học sinh tiểu học
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: Giới thiệu về toán học\n- Toán học là gì\n- Tại sao cần học toán\nSlide 2: Phép cộng cơ bản\n- Cách cộng\n- Ví dụ đơn giản",
    "num_slides": 3,
    "theme": "modern-green",
    "additional_info": "Học sinh lớp 1-2, ngôn ngữ rất đơn giản, nhiều hình ảnh vui nhộn, tránh số lớn"
  }'
```

### Ví dụ 2: Nhân viên y tế
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: COVID-19 prevention\n- Washing hands\n- Wearing masks\nSlide 2: Vaccination\n- Benefits\n- Safety",
    "num_slides": 4,
    "theme": "modern-blue",
    "additional_info": "Nhân viên y tế, thuật ngữ chuyên môn, cập nhật theo WHO guidelines, nghiêm túc"
  }'
```

### Ví dụ 3: Sinh viên đại học
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": {
      "title": "Machine Learning cơ bản",
      "slides": [
        {
          "title": "Giới thiệu AI",
          "layout": "hero",
          "cards": [
            {
              "title": "AI là gì",
              "bullet_points": ["Định nghĩa", "Ứng dụng"],
              "image_keywords": "artificial intelligence"
            }
          ]
        }
      ]
    },
    "num_slides": 5,
    "theme": "modern-purple",
    "additional_info": "Sinh viên công nghệ thông tin năm 3, có kiến thức lập trình, cần ví dụ code Python, thuật ngữ kỹ thuật"
  }'
```

## 🧪 Test Cases khác

### PowerShell (Windows)
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/generate-presentation" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{
    "prompt": "Kỹ năng giao tiếp hiệu quả",
    "num_slides": 3,
    "theme": "modern-blue",
    "additional_info": "Nhân viên văn phòng, tập trung kỹ năng thực tế, ví dụ tình huống cụ thể"
  }'
```

### Without additional_info (vẫn hoạt động như cũ)
```bash
curl -X POST "http://localhost:8000/generate-presentation" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Python programming basics",
    "num_slides": 4,
    "theme": "modern-green"
  }'
```

## 📝 Ví dụ additional_info hay

- **Trẻ em**: "Dành cho trẻ 3-6 tuổi, ngôn ngữ đơn giản, vui nhộn, nhiều hình ảnh, không bạo lực"
- **Doanh nhân**: "CEO/Manager, tập trung ROI, số liệu, hiệu quả kinh doanh, chuyên nghiệp"
- **Học sinh**: "Học sinh lớp 10, dễ hiểu, có ví dụ thực tế, phù hợp chương trình học"
- **Y tế**: "Bác sĩ/Y tá, thuật ngữ chuyên môn, cập nhật guideline, nghiêm túc"
- **Kỹ thuật**: "Kỹ sư IT, chi tiết kỹ thuật, code examples, best practices"
- **Hội thảo**: "Khán giả đa dạng, formal, 30 phút presentation, Q&A cuối"
