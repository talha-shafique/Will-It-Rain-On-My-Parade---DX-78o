# Simple NASA API test with minimal data
import requests
import json

def quick_nasa_test():
    """Quick test with just 1 year of data"""
    print("⚡ Quick NASA POWER test (1 year only)...")

    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        'parameters': 'T2M,PRECTOTCORR',  # Just 2 parameters
        'community': 'AG',
        'longitude': -74.0060,  # New York
        'latitude': 40.7128,
        'start': '20230101',    # Just 2023
        'end': '20231231',
        'format': 'JSON'
    }

    print(f"🌍 Testing: New York (40.7128, -74.0060)")
    print(f"📅 Date range: 2023 only")

    try:
        response = requests.get(url, params=params, timeout=60)
        print(f"📊 Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print("✅ SUCCESS! NASA API is working with small requests")

            if 'properties' in data and 'parameter' in data['properties']:
                param_data = data['properties']['parameter']
                if 'T2M' in param_data:
                    data_points = len(param_data['T2M'])
                    print(f"📈 Retrieved {data_points} days of temperature data")
                    return True
        else:
            print(f"❌ Failed: {response.status_code}")

    except Exception as e:
        print(f"❌ Error: {e}")

    return False

if __name__ == "__main__":
    quick_nasa_test()
