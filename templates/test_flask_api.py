# Test if your Flask API endpoint is working
import requests
import json

def test_flask_api():
    """Test the local Flask API endpoint"""
    print("🧪 Testing Flask API endpoint...")

    url = "http://127.0.0.1:5000/api/weather_probability"

    test_data = {
        "latitude": 40.7128,
        "longitude": -74.0060,
        "date": "2024-06-15",
        "location_name": "Test Location"
    }

    try:
        print(f"🔄 Sending POST request to {url}")
        print(f"📋 Data: {test_data}")

        response = requests.post(
            url,
            json=test_data,
            timeout=10  # Short timeout for initial test
        )

        print(f"📊 Status Code: {response.status_code}")

        if response.status_code == 200:
            print("✅ Flask API is responding!")
            data = response.json()
            if data.get('success'):
                print("✅ API returned success response")
            else:
                print(f"❌ API error: {data.get('error')}")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response: {response.text}")

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Flask server")
        print("💡 Make sure Flask is running on http://127.0.0.1:5000")

    except requests.exceptions.Timeout:
        print("⏰ Flask API timeout")
        print("💡 This suggests NASA API is taking too long")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_flask_api()
