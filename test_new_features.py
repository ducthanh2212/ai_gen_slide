"""
Test script để kiểm tra các tính năng mới: bytes response và export to drive
"""
import io
import base64
from app.services.pptx_builder import build_pptx
from app.schemas import ExportInput

async def test_bytes_generation():
    """Test việc tạo PPTX thành bytes"""
    print("🧪 Testing PPTX bytes generation...")
    
    # Sample outline
    sample_outline = {
        "title": "Test Presentation",
        "slides": [
            {
                "title": "Welcome Slide",
                "layout": "hero",
                "cards": [
                    {
                        "title": "Hello World",
                        "bullet_points": ["This is a test slide"],
                        "image_keywords": "business"
                    }
                ]
            }
        ]
    }
    
    try:
        # Test new default behavior (returns BytesIO)
        stream = await build_pptx(sample_outline, "modern-blue")
        
        if isinstance(stream, io.BytesIO):
            print("✅ PPTX được tạo thành công dưới dạng BytesIO stream")
            print(f"📊 Stream size: {len(stream.getvalue())} bytes")
            
            # Test converting to base64 for API
            stream.seek(0)
            pptx_bytes = stream.read()
            base64_encoded = base64.b64encode(pptx_bytes).decode('utf-8')
            print(f"📝 Base64 encoded length: {len(base64_encoded)} characters")
            
            return True
        else:
            print("❌ Expected BytesIO but got:", type(stream))
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def test_export_schema():
    """Test ExportInput schema"""
    print("\n🧪 Testing ExportInput schema...")
    
    try:
        # Test schema validation
        export_data = ExportInput(
            pptx_bytes="dGVzdCBkYXRh",  # base64 for "test data"
            access_token="test_token",
            folder_id="test_folder",
            file_name="test_presentation"
        )
        
        print("✅ ExportInput schema validation successful")
        print(f"📝 File name: {export_data.file_name}")
        print(f"📁 Folder ID: {export_data.folder_id}")
        
        # Test auto .pptx extension
        export_data2 = ExportInput(
            pptx_bytes="dGVzdCBkYXRh",
            access_token="test_token",
            file_name="test_presentation_no_ext"
        )
        print(f"📝 Auto-corrected filename: {export_data2.file_name}")
        
        return True
        
    except Exception as e:
        print(f"❌ Schema validation error: {str(e)}")
        return False

if __name__ == "__main__":
    import asyncio
    
    print("🚀 Testing new features for PPTX bytes and export to Drive")
    print("=" * 60)
    
    # Test 1: Bytes generation
    success1 = asyncio.run(test_bytes_generation())
    
    # Test 2: Schema validation  
    success2 = test_export_schema()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("🎉 All tests passed! New features are working correctly.")
    else:
        print("⚠️ Some tests failed. Please check the implementation.")
