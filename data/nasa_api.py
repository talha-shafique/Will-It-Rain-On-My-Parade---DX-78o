import requests
import pandas as pd
from datetime import datetime
import time
import numpy as np
import asyncio
import aiohttp
from pydap.client import open_url
from pydap.cas.urs import setup_session
import os

class NASAWeatherAPI:
    """Robust interface to NASA POWER API with better error handling"""

    def __init__(self):
        self.base_url = 'https://power.larc.nasa.gov/api/temporal/daily/point'
        self.session = requests.Session()
        # Use fewer parameters to reduce request size and chance of errors
        self.weather_parameters = ['T2M', 'T2M_MAX', 'T2M_MIN', 'PRECTOTCORR', 'WS10M_MAX', 'RH2M']

        # Set reasonable request headers
        self.session.headers.update({
            'User-Agent': 'NASA-Space-Apps-Challenge-2025/1.0'
        })

        # Configure Earthdata login
        self.earthdata_username = os.environ.get('NASA_USERNAME')
        self.earthdata_password = os.environ.get('NASA_PASSWORD')
        if self.earthdata_username and self.earthdata_password:
            setup_session(self.earthdata_username, self.earthdata_password, check_url=self.base_url)

    async def _fetch_power_data(self, session, params):
        start_time = datetime.now()
        print(f"[{start_time}] Fetching POWER data with params: {params}")
        async with session.get(self.base_url, params=params, timeout=aiohttp.ClientTimeout(total=120)) as response:
            response.raise_for_status()
            json_data = await response.json()
            end_time = datetime.now()
            print(f"[{end_time}] POWER data fetched in {end_time - start_time}")
            return json_data

    async def get_historical_data(self, latitude, longitude, start_year=2018, end_year=2023):
        """
        Fetch historical weather data with robust error handling

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            start_year: Starting year (reduced range for reliability)
            end_year: Ending year

        Returns:
            pandas DataFrame or None if error
        """
        start_time = datetime.now()
        print(f"[{start_time}] Requesting NASA POWER data for ({latitude:.4f}, {longitude:.4f}) from {start_year}-{end_year}")

        start_date_str = f"{start_year}0101"
        end_date_str = f"{end_year}1231"

        params = {
            'parameters': ','.join(self.weather_parameters),
            'community': 'AG',  # Agricultural community
            'longitude': longitude,
            'latitude': latitude,
            'start': start_date_str,
            'end': end_date_str,
            'format': 'JSON'
        }

        max_retries = 3
        async with aiohttp.ClientSession() as session:
            for attempt in range(max_retries):
                try:
                    print(f"[{datetime.now()}] Attempt {attempt + 1}/{max_retries} - Contacting NASA POWER servers...")
                    data = await self._fetch_power_data(session, params)
                    print(f"[{datetime.now()}] Successfully received JSON response from POWER API. Data size: {len(str(data))} chars")

                    if 'properties' not in data:
                        print(f"[{datetime.now()}] ❌ Invalid response structure from POWER API. Keys: {list(data.keys())}")
                        if 'error' in data:
                            print(f"[{datetime.now()}] NASA API Error: {data['error']}")
                        continue

                    parameter_data = data['properties']['parameter']

                    if not parameter_data:
                        print(f"[{datetime.now()}] ❌ No parameter data in response from POWER API")
                        continue

                    df = self._convert_to_dataframe(parameter_data)

                    if df is not None and not df.empty:
                        end_time = datetime.now()
                        print(f"[{end_time}] ✅ Successfully processed {len(df)} days of data from POWER API in {end_time - start_time}")
                        return df
                    else:
                        print(f"[{datetime.now()}] ❌ Failed to create DataFrame from NASA POWER data")
                        continue

                except aiohttp.ClientError as e:
                    print(f"[{datetime.now()}] 🌐 Connection error or timeout from POWER API on attempt {attempt + 1}: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(5) # Wait before retry
                    continue
                except Exception as e:
                    print(f"[{datetime.now()}] ❓ Unexpected error from POWER API: {e}")
                    continue

        print(f"[{datetime.now()}] 💥 All attempts failed - NASA POWER API is not responding")
        return None

    async def get_dust_concentration(self, latitude, longitude, start_date, end_date):
        start_time = datetime.now()
        print(f"[{start_time}] Requesting MERRA-2 dust data for ({latitude:.4f}, {longitude:.4f}) on {start_date.strftime('%Y-%m-%d')}")
        try:
            url = f'https://goldsmr4.gesdisc.eosdis.nasa.gov/opendap/MERRA2/M2T1NXAER.5.12.4/{start_date.year}/{start_date.month:02d}/MERRA2_100.tavg1_2d_aer_Nx.{start_date.year}{start_date.month:02d}{start_date.day:02d}.nc4'
            print(f"[{datetime.now()}] MERRA-2 OPeNDAP URL: {url}")
            dataset = open_url(url)
            dust_concentration = dataset['DUCMASS']
            data = dust_concentration.sel(lat=latitude, lon=longitude, method='nearest')
            end_time = datetime.now()
            print(f"[{end_time}] ✅ Successfully retrieved MERRA-2 dust data in {end_time - start_time}")
            return data
        except Exception as e:
            end_time = datetime.now()
            print(f"[{end_time}] ❌ Error getting dust concentration data: {e} (after {end_time - start_time})")
            return None

    async def get_snowfall_data(self, latitude, longitude, start_date, end_date):
        start_time = datetime.now()
        print(f"[{start_time}] Requesting GLDAS snowfall data for ({latitude:.4f}, {longitude:.4f}) on {start_date.strftime('%Y-%m-%d')}")
        try:
            url = f'https://hydro1.gesdisc.eosdis.nasa.gov/opendap/GLDAS/GLDAS_NOAH025_3H.2.1/{start_date.year}/{start_date.timetuple().tm_yday:03d}/GLDAS_NOAH025_3H.A{start_date.year}{start_date.month:02d}{start_date.day:02d}.0000.021.nc4'
            print(f"[{datetime.now()}] GLDAS OPeNDAP URL: {url}")
            dataset = open_url(url)
            snowfall = dataset['Snowf_tavg']
            data = snowfall.sel(lat=latitude, lon=longitude, method='nearest')
            end_time = datetime.now()
            print(f"[{end_time}] ✅ Successfully retrieved GLDAS snowfall data in {end_time - start_time}")
            return data
        except Exception as e:
            end_time = datetime.now()
            print(f"[{end_time}] ❌ Error getting snowfall data: {e} (after {end_time - start_time})")
            return None

    async def get_snow_depth_data(self, latitude, longitude, start_date, end_date):
        start_time = datetime.now()
        print(f"[{start_time}] Requesting GLDAS snow depth data for ({latitude:.4f}, {longitude:.4f}) on {start_date.strftime('%Y-%m-%d')}")
        try:
            url = f'https://hydro1.gesdisc.eosdis.nasa.gov/opendap/GLDAS/GLDAS_NOAH025_3H.2.1/{start_date.year}/{start_date.timetuple().tm_yday:03d}/GLDAS_NOAH025_3H.A{start_date.year}{start_date.month:02d}{start_date.day:02d}.0000.021.nc4'
            print(f"[{datetime.now()}] GLDAS OPeNDAP URL: {url}")
            dataset = open_url(url)
            snow_depth = dataset['SnowDepth_inst']
            data = snow_depth.sel(lat=latitude, lon=longitude, method='nearest')
            end_time = datetime.now()
            print(f"[{end_time}] ✅ Successfully retrieved GLDAS snow depth data in {end_time - start_time}")
            return data
        except Exception as e:
            end_time = datetime.now()
            print(f"[{end_time}] ❌ Error getting snow depth data: {e} (after {end_time - start_time})")
            return None

    async def get_time_series_data(self, latitude, longitude, start_year, end_year, parameter):
        start_time = datetime.now()
        print(f"[{start_time}] Requesting time series data for {parameter} at ({latitude:.4f}, {longitude:.4f}) from {start_year}-{end_year}")
        start_date_str = f"{start_year}0101"
        end_date_str = f"{end_year}1231"

        params = {
            'parameters': parameter,
            'community': 'AG',
            'longitude': longitude,
            'latitude': latitude,
            'start': start_date_str,
            'end': end_date_str,
            'format': 'JSON'
        }

        async with aiohttp.ClientSession() as session:
            try:
                data = await self._fetch_power_data(session, params)
                parameter_data = data['properties']['parameter'][parameter]

                df_data = {'date': [], parameter: []}
                for date_str, value in parameter_data.items():
                    df_data['date'].append(datetime.strptime(date_str, '%Y%m%d'))
                    df_data[parameter].append(float(value) if value != -999.0 else np.nan)
                
                df = pd.DataFrame(df_data)
                df = df.dropna()
                end_time = datetime.now()
                print(f"[{end_time}] ✅ Successfully retrieved time series data for {parameter} in {end_time - start_time}")
                return df

            except aiohttp.ClientError as e:
                end_time = datetime.now()
                print(f"[{end_time}] ❌ Error getting time series data for {parameter}: {e} (after {end_time - start_time})")
                return None
            except Exception as e:
                end_time = datetime.now()
                print(f"[{end_time}] ❓ Unexpected error getting time series data for {parameter}: {e} (after {end_time - start_time})")
                return None

    def _convert_to_dataframe(self, parameter_data):
        """Convert NASA parameter data to pandas DataFrame"""
        try:
            # Get dates from first parameter
            first_param = list(parameter_data.keys())[0]
            dates = list(parameter_data[first_param].keys())

            if not dates:
                print("❌ No dates in parameter data")
                return None

            print(f"[{datetime.now()}] 📅 Processing {len(dates)} dates")

            # Create DataFrame structure
            df_data = {}

            # Convert dates
            try:
                df_data['date'] = [datetime.strptime(date, '%Y%m%d') for date in dates]
            except ValueError as e:
                print(f"[{datetime.now()}] ❌ Date parsing error: {e}")
                return None

            # Extract parameter values
            for param in self.weather_parameters:
                if param in parameter_data:
                    values = []
                    for date in dates:
                        value = parameter_data[param].get(date)
                        # Handle NASA missing value indicator (-999.0)
                        if value == -999.0 or value is None:
                            values.append(np.nan)
                        else:
                            values.append(float(value))
                    df_data[param] = values
                    print(f"[{datetime.now()}] ✅ Processed {param}: {len([v for v in values if not np.isnan(v)])} valid values")

            # Create DataFrame
            df = pd.DataFrame(df_data)

            # Add derived columns
            df['year'] = df['date'].dt.year
            df['month'] = df['date'].dt.month  
            df['day_of_year'] = df['date'].dt.dayofyear

            # Remove rows with all missing weather data
            weather_cols = [col for col in self.weather_parameters if col in df.columns]
            if weather_cols:
                before_count = len(df)
                df = df.dropna(subset=weather_cols, how='all')
                after_count = len(df)
                print(f"[{datetime.now()}] 🧹 Removed {before_count - after_count} rows with missing data")

            return df if not df.empty else None

        except Exception as e:
            print(f"[{datetime.now()}] ❌ Error converting to DataFrame: {e}")
            return None

    def get_parameter_metadata(self, parameter):
        """Get metadata (units, description, source) for a given parameter"""
        metadata = {
            'T2M': {'unit': '°C', 'description': 'Air Temperature at 2 Meters', 'source': 'NASA POWER'},
            'T2M_MAX': {'unit': '°C', 'description': 'Maximum Air Temperature at 2 Meters', 'source': 'NASA POWER'},
            'T2M_MIN': {'unit': '°C', 'description': 'Minimum Air Temperature at 2 Meters', 'source': 'NASA POWER'},
            'PRECTOTCORR': {'unit': 'mm/day', 'description': 'Precipitation Totals', 'source': 'NASA POWER'},
            'WS10M_MAX': {'unit': 'm/s', 'description': 'Maximum Wind Speed at 10 Meters', 'source': 'NASA POWER'},
            'RH2M': {'unit': '%', 'description': 'Relative Humidity at 2 Meters', 'source': 'NASA POWER'},
            'DUCMASS': {'unit': 'kg/m^2', 'description': 'Dust Column Mass Density', 'source': 'MERRA-2'},
            'Snowf_tavg': {'unit': 'kg/m^2/s', 'description': 'Snowfall Rate', 'source': 'GLDAS'},
            'SnowDepth_inst': {'unit': 'm', 'description': 'Snow Depth', 'source': 'GLDAS'},
        }
        return metadata.get(parameter, {'unit': '', 'description': '', 'source': 'Unknown'})

    def test_connection(self):
        """Test NASA API connection with minimal request"""
        print("🔍 Testing NASA POWER API connection...")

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
            response = self.session.get(self.base_url, params=params, timeout=30)
            if response.status_code == 200:
                print("✅ NASA API connection successful!")
                return True
            else:
                print(f"❌ NASA API returned status: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False
