"""
Test script để kiểm tra API endpoint và xem logging
"""
import requests
import json

def test_api():
    """Test API endpoint"""
    url = "http://localhost:8000/generate-presentation"
    
    data = {
        "prompt": "Python programming",
        "num_slides": 3,
        "theme": "modern-blue"
    }
    
    print("🧪 Testing API endpoint...")
    print(f"📡 URL: {url}")
    print(f"📝 Data: {data}")
    
    try:
        response = requests.post(url, json=data, timeout=30)
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ API call successful!")
            print(f"📁 File created: {result.get('file_path', 'N/A')}")
            print(f"📝 Title: {result.get('title', 'N/A')}")
        else:
            print(f"❌ API call failed: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed - make sure server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_api()
