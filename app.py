from flask import Flask, render_template, request, jsonify, send_file
import os
from datetime import datetime, timedelta
import json
import io
import csv
import uuid
import threading
import asyncio

from data.nasa_api import NASAWeatherAPI
from data.weather_analysis import WeatherAnalyzer
from utils.helpers import format_date, calculate_day_of_year

app = Flask(__name__)
app.config.from_object('config')

# In-memory task queue and results store
tasks = {}
results = {}

# Initialize NASA API and Weather Analyzer
nasa_api = NASAWeatherAPI()
weather_analyzer = WeatherAnalyzer()

async def process_weather_analysis(task_id, latitude, longitude, target_date, location_name):
    """Function to be executed in a background thread"""
    start_time = datetime.now()
    try:
        print(f"[{start_time}] Starting background task {task_id} for {location_name}")

        # Parse target date
        target_datetime = datetime.strptime(target_date, '%Y-%m-%d')
        day_of_year = target_datetime.timetuple().tm_yday
        month = target_datetime.month

        # Fetch data concurrently
        print(f"[{datetime.now()}] Initiating concurrent data fetches...")
        historical_data_task = nasa_api.get_historical_data(
            latitude=latitude,
            longitude=longitude,
            start_year=1981,
            end_year=2023
        )
        dust_data_task = nasa_api.get_dust_concentration(
            latitude=latitude,
            longitude=longitude,
            start_date=target_datetime,
            end_date=target_datetime
        )
        snowfall_data_task = nasa_api.get_snowfall_data(
            latitude=latitude,
            longitude=longitude,
            start_date=target_datetime,
            end_date=target_datetime
        )
        snow_depth_data_task = nasa_api.get_snow_depth_data(
            latitude=latitude,
            longitude=longitude,
            start_date=target_datetime,
            end_date=target_datetime
        )

        historical_data, dust_data, snowfall_data, snow_depth_data = await asyncio.gather(
            historical_data_task,
            dust_data_task,
            snowfall_data_task,
            snow_depth_data_task
        )
        print(f"[{datetime.now()}] All data fetches completed.")

        if historical_data is None or historical_data.empty:
            raise ValueError("No historical weather data available for this location.")

        # Analyze weather probabilities
        print(f"[{datetime.now()}] Calculating weather probabilities...")
        weather_probs = weather_analyzer.calculate_probabilities(
            historical_data,
            day_of_year=day_of_year,
            month=month,
            dust_data=dust_data,
            snowfall_data=snowfall_data,
            snow_depth_data=snow_depth_data
        )
        print(f"[{datetime.now()}] Weather probabilities calculated.")

        # Analyze climate trends
        print(f"[{datetime.now()}] Analyzing climate trends...")
        trends = weather_analyzer.analyze_trends(historical_data, month)
        print(f"[{datetime.now()}] Climate trends analyzed.")

        # Get historical statistics
        print(f"[{datetime.now()}] Getting historical statistics...")
        historical_stats = weather_analyzer.get_historical_stats(historical_data, month)
        print(f"[{datetime.now()}] Historical statistics retrieved.")

        # Store results
        results[task_id] = {
            'status': 'completed',
            'data': {
                'location': {
                    'name': location_name,
                    'latitude': latitude,
                    'longitude': longitude,
                    'date': target_date
                },
                'probabilities': weather_probs,
                'trends': trends,
                'historical_stats': historical_stats,
                'success': True
            }
        }
        end_time = datetime.now()
        print(f"[{end_time}] Task {task_id} completed successfully in {end_time - start_time}")

    except Exception as e:
        end_time = datetime.now()
        error_msg = f'Error processing task {task_id}: {str(e)}'
        print(f"[{end_time}] Error: {error_msg} (Task failed after {end_time - start_time})")
        results[task_id] = {
            'status': 'failed',
            'error': error_msg
        }

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/weather_analysis', methods=['POST'])
def submit_weather_analysis():
    """API endpoint to submit a weather analysis task"""
    try:
        data = request.get_json()
        latitude = float(data.get('latitude'))
        longitude = float(data.get('longitude'))
        target_date = data.get('date')
        location_name = data.get('location_name', f"{latitude:.2f}, {longitude:.2f}")

        # Simple validation
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return jsonify({'error': 'Invalid coordinates', 'success': False}), 400
        
        try:
            datetime.strptime(target_date, '%Y-%m-%d')
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD', 'success': False}), 400

        # Create a new task
        task_id = str(uuid.uuid4())
        tasks[task_id] = {
            'status': 'running',
            'submitted': datetime.now().isoformat()
        }
        results[task_id] = {'status': 'running'}

        # Start background task using asyncio
        asyncio.run_coroutine_threadsafe(
            process_weather_analysis(task_id, latitude, longitude, target_date, location_name),
            app.loop
        )

        print(f"Task {task_id} submitted for {location_name}")
        return jsonify({
            'success': True,
            'task_id': task_id,
            'status_url': f'/api/weather_analysis/{task_id}'
        })

    except Exception as e:
        return jsonify({'error': f'Error submitting task: {str(e)}', 'success': False}), 500

@app.route('/api/weather_analysis/<task_id>', methods=['GET'])
def get_analysis_status(task_id):
    """API endpoint to get the status and result of a task"""
    result = results.get(task_id)
    if not result:
        return jsonify({'status': 'not_found'}), 404
    
    if result['status'] == 'completed':
        return jsonify(result['data'])
    elif result['status'] == 'failed':
        return jsonify({'error': result['error'], 'success': False}), 500
    else:
        return jsonify({'status': 'running'})

@app.route('/api/time_series', methods=['POST'])
async def get_time_series():
    try:
        data = request.get_json()
        latitude = float(data.get('latitude'))
        longitude = float(data.get('longitude'))
        parameter = data.get('parameter')
        start_year = int(data.get('start_year', 1981))
        end_year = int(data.get('end_year', 2023))

        if not parameter:
            return jsonify({'error': 'Parameter is required', 'success': False}), 400

        time_series_df = await nasa_api.get_time_series_data(
            latitude=latitude,
            longitude=longitude,
            start_year=start_year,
            end_year=end_year,
            parameter=parameter
        )

        if time_series_df is None or time_series_df.empty:
            return jsonify({'error': 'No time series data available', 'success': False}), 400

        # Convert DataFrame to a list of dictionaries for JSON response
        time_series_data = time_series_df.to_dict(orient='records')

        return jsonify({'success': True, 'data': time_series_data})

    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/download_data', methods=['POST'])
def download_data():
    """Download weather data as CSV"""
    try:
        data = request.get_json()
        location = data.get('location')
        probs = data.get('probabilities')

        if not location or not probs:
            return jsonify({'error': 'Missing location or probabilities data in the request'}), 400

        # Prepare JSON response with metadata
        json_response = {
            'location': location,
            'probabilities': probs,
            'metadata': {}
        }

        for param_key, prob_key in [
            ('PRECTOTCORR', 'rain_probability'),
            ('T2M_MAX', 'hot_temperature_probability'),
            ('T2M_MIN', 'cold_temperature_probability'),
            ('WS10M_MAX', 'high_wind_probability'),
            ('DUCMASS', 'dusty_probability'),
            ('Snowf_tavg', 'snowy_probability'),
            ('SnowDepth_inst', 'deep_snow_probability'),
            ('RH2M', 'uncomfortable_conditions_probability')
        ]:
            if prob_key in probs:
                json_response['metadata'][param_key] = nasa_api.get_parameter_metadata(param_key)

        # For JSON download, return the structured JSON response
        if request.headers.get('Accept') == 'application/json':
            return jsonify(json_response)

        # For CSV download, proceed as before
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Location', 'Latitude', 'Longitude', 'Date',
            'Rain Probability (%)', 'Hot Temperature Probability (%)',
            'Cold Temperature Probability (%)', 'High Wind Probability (%)',
            'Dusty Probability (%)', 'Snowy Probability (%)', 'Deep Snow Probability (%)',
            'Uncomfortable Conditions Probability (%)'
        ])

        # Write data
        writer.writerow([
            location.get('name', ''),
            location.get('latitude', ''),
            location.get('longitude', ''),
            location.get('date', ''),
            probs.get('rain_probability', ''),
            probs.get('hot_temperature_probability', ''),
            probs.get('cold_temperature_probability', ''),
            probs.get('high_wind_probability', ''),
            probs.get('dusty_probability', ''),
            probs.get('snowy_probability', ''),
            probs.get('deep_snow_probability', ''),
            probs.get('uncomfortable_conditions_probability', '')
        ])

        # Add metadata to CSV
        writer.writerow([]) # Empty row for separation
        writer.writerow(['Metadata:'])
        for param_key, prob_key in [
            ('PRECTOTCORR', 'rain_probability'),
            ('T2M_MAX', 'hot_temperature_probability'),
            ('T2M_MIN', 'cold_temperature_probability'),
            ('WS10M_MAX', 'high_wind_probability'),
            ('DUCMASS', 'dusty_probability'),
            ('Snowf_tavg', 'snowy_probability'),
            ('SnowDepth_inst', 'deep_snow_probability'),
            ('RH2M', 'uncomfortable_conditions_probability')
        ]:
            if prob_key in probs:
                metadata = nasa_api.get_parameter_metadata(param_key)
                writer.writerow([f'{metadata['description']} ({metadata['unit']})', f'Source: {metadata['source']}'])

        output.seek(0)
        csv_file = io.BytesIO(output.getvalue().encode('utf-8'))

        return send_file(
            csv_file,
            mimetype='text/csv',
            as_attachment=True,
            download_name="weather_analysis.csv"
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("🚀 Starting NASA Weather App...")
    # The Flask app runs in the main thread, and the asyncio event loop runs in a background thread.
    # The background tasks are submitted to the asyncio loop from the Flask routes.
    
    def run_asyncio_loop(loop):
        asyncio.set_event_loop(loop)
        loop.run_forever()

    # Create and run the asyncio event loop in a background thread
    loop = asyncio.new_event_loop()
    app.loop = loop  # Attach the loop to the app object so routes can access it
    t = threading.Thread(target=run_asyncio_loop, args=(loop,))
    t.daemon = True
    t.start()
    print("🌀 Asyncio event loop running in background thread.")

    # Run the Flask app in the main thread
    # Note: use_reloader=False is important to prevent the app from starting twice,
    # which would cause issues with the background thread setup.
    app.run(host='0.0.0.0', port=5000, use_reloader=False)
