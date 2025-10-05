from datetime import datetime
import re

def format_date(date_str):
    try:
        formats = ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']
        for fmt in formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                continue
        return date_str
    except Exception:
        return date_str

def calculate_day_of_year(date_str):
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        return date_obj.timetuple().tm_yday
    except ValueError:
        return 1

def validate_coordinates(latitude, longitude):
    if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
        return False, "Coordinates must be numeric values"
    
    if not (-90 <= latitude <= 90):
        return False, "Latitude must be between -90 and 90 degrees"
    
    if not (-180 <= longitude <= 180):
        return False, "Longitude must be between -180 and 180 degrees"
    
    return True, ""

def format_probability(probability):
    if probability is None or probability < 0:
        return "N/A"
    
    if probability < 0.1:
        return "< 0.1%"
    elif probability > 99.9:
        return "> 99.9%"
    else:
        return f"{probability:.1f}%"
