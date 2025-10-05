# NASA POWER API Test Script
# This will help us diagnose the network error

import requests
import json
from datetime import datetime

def test_nasa_power_api():
    """Test NASA POWER API with simple request"""
    print("🛰️  Testing NASA POWER API Connection...")
    print("=" * 45)

    # Test coordinates (New York City)
    latitude = 40.7128
    longitude = -74.0060

    # NASA POWER API parameters
    base_url = 'https://power.larc.nasa.gov/api/temporal/daily/point'

    # Simple test - just one year of data
    params = {
        'parameters': 'T2M,PRECTOTCORR',  # Just 2 parameters for testing
        'community': 'AG',
        'longitude': longitude,
        'latitude': latitude,
        'start': '20200101',  # Just 2020 data
        'end': '20201231',
        'format': 'JSON'
    }

    print(f"📍 Testing location: {latitude}, {longitude}")
    print(f"🌐 URL: {base_url}")
    print(f"📋 Parameters: {params}")
    print()

    try:
        print("🔄 Making request to NASA POWER API...")

        # Make the request with timeout
        response = requests.get(base_url, params=params, timeout=60)

        print(f"📊 Response Status: {response.status_code}")
        print(f"⏱️  Response Time: {response.elapsed.total_seconds():.2f} seconds")

        if response.status_code == 200:
            data = response.json()
            print("✅ SUCCESS! NASA API is working")
            print(f"📄 Response keys: {list(data.keys())}")

            if 'properties' in data:
                props = data['properties']
                print(f"📊 Properties keys: {list(props.keys())}")

                if 'parameter' in props:
                    params_data = props['parameter']
                    print(f"🌡️  Available parameters: {list(params_data.keys())}")

                    # Count data points
                    if 'T2M' in params_data:
                        data_points = len(params_data['T2M'])
                        print(f"📈 Data points retrieved: {data_points}")

                        # Show sample data
                        sample_dates = list(params_data['T2M'].keys())[:5]
                        print(f"📅 Sample dates: {sample_dates}")

                        return True

        else:
            print(f"❌ ERROR: HTTP {response.status_code}")
            print(f"📄 Response: {response.text[:500]}...")
            return False

    except requests.exceptions.Timeout:
        print("⏰ TIMEOUT: NASA API took too long to respond")
        print("💡 Try increasing timeout or using fewer years of data")
        return False

    except requests.exceptions.ConnectionError:
        print("🌐 CONNECTION ERROR: Cannot reach NASA servers")
        print("💡 Check internet connection or try again later")
        return False

    except requests.exceptions.RequestException as e:
        print(f"🚫 REQUEST ERROR: {e}")
        return False

    except json.JSONDecodeError:
        print("📄 JSON ERROR: Invalid response from NASA API")
        print(f"📝 Raw response: {response.text[:200]}...")
        return False

    except Exception as e:
        print(f"❓ UNEXPECTED ERROR: {e}")
        return False

def test_simple_request():
    """Test a very simple NASA request"""
    print("\n🔍 Testing minimal NASA request...")

    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        'parameters': 'T2M',
        'community': 'AG',
        'longitude': -74.0060,
        'latitude': 40.7128,
        'start': '20230101',
        'end': '20230102',
        'format': 'JSON'
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Minimal request WORKS!")
            return True
        else:
            print(f"❌ Status: {response.status_code}")
            print(f"Response: {response.text[:200]}")
    except Exception as e:
        print(f"❌ Error: {e}")

    return False

if __name__ == "__main__":
    print("🛰️  NASA POWER API Diagnostic Tool")
    print("NASA Space Apps Challenge 2025")
    print("=" * 50)
    print()

    # Test 1: Full request
    success1 = test_nasa_power_api()

    # Test 2: Minimal request
    success2 = test_simple_request()

    print("\n" + "=" * 50)
    print("📋 DIAGNOSTIC RESULTS:")
    print(f"Full API test: {'✅ PASS' if success1 else '❌ FAIL'}")
    print(f"Minimal test: {'✅ PASS' if success2 else '❌ FAIL'}")

    if success1 or success2:
        print("\n💡 NASA API is working! The issue might be in your Flask app.")
        print("Check your app.py for proper error handling.")
    else:
        print("\n🚨 NASA API is not responding properly.")
        print("This could be temporary - try again in a few minutes.")
