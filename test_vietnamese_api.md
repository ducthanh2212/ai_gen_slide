# Test API mới với tiếng Việt

## Ví dụ 1: Outline văn bản tiếng Việt
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: Giới thiệu về AI\n- AI là gì?\n- Tại sao AI quan trọng?\n\nSlide 2: Ứng dụng AI\n- Y tế\n- Giáo dục\n- Kinh doanh\n\nSlide 3: Tương lai của AI\n- Xu hướng phát triển\n- Thách thức",
    "num_slides": 4,
    "theme": "modern-blue"
  }'
```

## Ví dụ 2: Outline về công nghệ
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": "Slide 1: Blockchain là gì\n- Định nghĩa\n- Cách hoạt động\n\nSlide 2: Lợi ích của Blockchain\n- Bảo mật\n- Minh bạch\n- Phi tập trung",
    "num_slides": 3,
    "theme": "modern-green"
  }'
```

## Ví dụ 3: Outline dạng JSON tiếng Việt
```bash
curl -X POST "http://localhost:8000/generate-from-outline" \
  -H "Content-Type: application/json" \
  -d '{
    "outline": {
      "title": "Khởi nghiệp thành công",
      "slides": [
        {
          "title": "Chuẩn bị khởi nghiệp",
          "layout": "hero",
          "cards": [
            {
              "title": "Ý tưởng kinh doanh",
              "bullet_points": ["Nghiên cứu thị trường", "Xác định khách hàng mục tiêu"],
              "image_keywords": "business idea startup"
            }
          ]
        }
      ]
    },
    "num_slides": 5,
    "theme": "modern-purple"
  }'
```

## Ví dụ 4: PowerShell (Windows)
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/generate-from-outline" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{
    "outline": "Slide 1: Học tiếng Anh hiệu quả\n- Phương pháp học\n- Tài liệu học tập\n\nSlide 2: Kỹ năng giao tiếp\n- Nghe nói\n- Đọc viết",
    "num_slides": 3,
    "theme": "modern-blue"
  }'
```

## Các theme có sẵn:
- modern-blue
- modern-green  
- modern-purple
- vibrant-orange
- elegant-gray
