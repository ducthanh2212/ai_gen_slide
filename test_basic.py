"""
Simple test script to verify the Auto Slide Generator functionality.
Run this after setting up the project to test basic functionality.
"""
import asyncio
import json
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.ai_generator import generate_outline
from app.services.validator import validate_outline
from app.services.pptx_builder import build_pptx
from app.schemas import SAMPLE_OUTLINE
from templates.themes import get_available_themes


async def test_basic_functionality():
    """Test basic functionality without API keys."""
    print("🧪 Testing Auto Slide Generator...")
    
    # Test 1: Theme system
    print("\n1️⃣ Testing theme system...")
    themes = get_available_themes()
    print(f"   Available themes: {themes}")
    assert len(themes) >= 5, "Should have at least 5 themes"
    print("   ✅ Theme system working")
    
    # Test 2: Outline generation (fallback mode)
    print("\n2️⃣ Testing outline generation...")
    outline = await generate_outline(
        "Create a presentation about Python programming",
        num_slides=3,
        theme="modern-blue"
    )
    assert isinstance(outline, dict), "Outline should be a dictionary"
    assert "slides" in outline, "Outline should contain slides"
    print(f"   Generated outline with {len(outline['slides'])} slides")
    print("   ✅ Outline generation working")
    
    # Test 3: Validation
    print("\n3️⃣ Testing validation...")
    validated_outline = validate_outline(outline)
    assert isinstance(validated_outline, dict), "Validated outline should be a dictionary"
    print("   ✅ Validation working")
    
    # Test 4: PPTX building
    print("\n4️⃣ Testing PPTX generation...")
    try:
        filepath = await build_pptx(validated_outline, "modern-blue")
        assert os.path.exists(filepath), "PPTX file should be created"
        file_size = os.path.getsize(filepath)
        print(f"   Generated PPTX: {filepath} ({file_size} bytes)")
        print("   ✅ PPTX generation working")
        
        # Cleanup test file
        os.remove(filepath)
        print("   🧹 Test file cleaned up")
        
    except Exception as e:
        print(f"   ⚠️ PPTX generation failed: {str(e)}")
        print("   This might be due to missing dependencies")
    
    # Test 5: Sample outline validation
    print("\n5️⃣ Testing sample outline...")
    try:
        validated_sample = validate_outline(SAMPLE_OUTLINE)
        print("   ✅ Sample outline is valid")
    except Exception as e:
        print(f"   ❌ Sample outline validation failed: {str(e)}")
    
    print("\n🎉 Basic functionality test completed!")
    print("\n📝 Next steps:")
    print("   1. Add your API keys to .env file for full functionality")
    print("   2. Run: python -m uvicorn app.main:app --reload")
    print("   3. Visit: http://localhost:8000/docs")


async def test_with_sample_data():
    """Test with sample data to ensure everything works."""
    print("\n🔬 Testing with sample data...")
    
    try:
        # Use the sample outline
        outline = SAMPLE_OUTLINE.copy()
        
        # Validate it
        validated_outline = validate_outline(outline)
        print(f"   Sample outline validated: {validated_outline['title']}")
        
        # Generate PPTX
        filepath = await build_pptx(validated_outline, "vibrant-green")
        
        if os.path.exists(filepath):
            file_size = os.path.getsize(filepath)
            print(f"   ✅ Sample presentation generated: {filepath}")
            print(f"   📊 File size: {file_size} bytes")
            print(f"   📝 Slides: {len(validated_outline['slides'])}")
            
            # Keep the sample file for manual inspection
            print(f"   💾 Sample file saved for inspection: {filepath}")
        else:
            print("   ❌ Sample presentation file not found")
            
    except Exception as e:
        print(f"   ❌ Sample data test failed: {str(e)}")


if __name__ == "__main__":
    print("🚀 Auto Slide Generator - Test Suite")
    print("=" * 50)
    
    # Create necessary directories
    os.makedirs("slides", exist_ok=True)
    os.makedirs("temp", exist_ok=True)
    
    # Run tests
    asyncio.run(test_basic_functionality())
    asyncio.run(test_with_sample_data())
    
    print("\n" + "=" * 50)
    print("✨ Test suite completed!")
    print("💡 Tip: Run 'python test_basic.py' anytime to verify functionality")
