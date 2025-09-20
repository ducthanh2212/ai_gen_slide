"""
Test script chỉ sử dụng Gemini API
"""
import os
import sys
import asyncio
from dotenv import load_dotenv

# Add app to path
sys.path.append(os.path.dirname(__file__))

def test_environment():
    """Kiểm tra environment."""
    print("🔧 Kiểm tra environment...")
    
    # Load environment
    load_dotenv()
    
    # Check Python version
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    print(f"   Python version: {python_version}")
    
    # Chỉ kiểm tra Gemini API key
    gemini_key = os.getenv("GEMINI_API_KEY")
    unsplash_key = os.getenv("UNSPLASH_API_KEY")
    
    print(f"   Gemini API key: {'✅ Có' if gemini_key else '❌ Chưa có (sẽ dùng fallback)'}")
    print(f"   Unsplash API key: {'✅ Có' if unsplash_key else '⚠️ Không có (sẽ dùng placeholder)'}")
    
    # Tạo thư mục cần thiết
    dirs = ["slides", "temp"]
    for dir_name in dirs:
        if os.path.exists(dir_name):
            print(f"   Thư mục {dir_name}: ✅ Đã có")
        else:
            os.makedirs(dir_name, exist_ok=True)
            print(f"   Thư mục {dir_name}: ✅ Đã tạo")
    
    return True

async def test_gemini_only():
    """Test chỉ sử dụng Gemini API."""
    print("\n🤖 Test Gemini API...")
    
    try:
        from app.services.ai_generator import generate_outline
        from app.services.validator import validate_outline
        from app.services.pptx_builder import build_pptx
        
        # Test 1: Generate outline bằng Gemini
        print("   1. Tạo outline bằng Gemini API...")
        outline = await generate_outline(
            "Tạo slide về lợi ích của năng lượng tái tạo", 
            num_slides=3, 
            theme="modern-blue"
        )
        print(f"      ✅ Tạo được {len(outline.get('slides', []))} slides")
        print(f"      Tiêu đề: {outline.get('title', 'N/A')}")
        
        # Test 2: Validate outline
        print("   2. Kiểm tra outline...")
        validated = validate_outline(outline)
        print("      ✅ Validate thành công")
        
        # Test 3: Build PPTX
        print("   3. Tạo file PowerPoint...")
        filepath = await build_pptx(validated, "modern-blue")
        if os.path.exists(filepath):
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"      ✅ Tạo PPTX thành công: {os.path.basename(filepath)} ({file_size:.1f} KB)")
        else:
            print("      ❌ Không tìm thấy file PPTX")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ Lỗi: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("TEST GEMINI API - AUTO SLIDE GENERATOR")
    print("=" * 60)
    
    # Test environment
    env_ok = test_environment()
    
    if env_ok:
        # Test Gemini functionality
        success = asyncio.run(test_gemini_only())
        
        print("\n" + "=" * 60)
        if success:
            print("🎉 Thành công! Chạy server bằng:")
            print("   uvicorn app.main:app --reload")
            print("   Sau đó vào: http://localhost:8000/docs")
        else:
            print("❌ Có lỗi xảy ra. Vui lòng kiểm tra cấu hình.")
        print("=" * 60)
    else:
        print("❌ Lỗi cấu hình environment.")
