import pandas as pd
import numpy as np

class WeatherAnalyzer:
    def __init__(self):
        self.temp_hot_threshold = 30.0
        self.temp_cold_threshold = 5.0
        self.precip_threshold = 1.0
        self.wind_threshold = 10.0
    
    def calculate_probabilities(self, df, day_of_year, month, window_days=15, dust_data=None, snowfall_data=None, snow_depth_data=None):
        if df is None or df.empty:
            return self._empty_probabilities()
        
        window_data = self._get_window_data(df, day_of_year, window_days)
        
        if window_data.empty:
            return self._empty_probabilities()
        
        probabilities = {}
        
        if 'T2M_MAX' in window_data.columns:
            hot_days = (window_data['T2M_MAX'] > self.temp_hot_threshold).sum()
            probabilities['hot_temperature_probability'] = (hot_days / len(window_data)) * 100
            probabilities['very_hot_probability'] = ((window_data['T2M_MAX'] > 35.0).sum() / len(window_data)) * 100
        
        if 'T2M_MIN' in window_data.columns:
            cold_days = (window_data['T2M_MIN'] < self.temp_cold_threshold).sum()
            probabilities['cold_temperature_probability'] = (cold_days / len(window_data)) * 100
            probabilities['very_cold_probability'] = ((window_data['T2M_MIN'] < 0.0).sum() / len(window_data)) * 100
        
        if 'PRECTOTCORR' in window_data.columns:
            rainy_days = (window_data['PRECTOTCORR'] > self.precip_threshold).sum()
            probabilities['rain_probability'] = (rainy_days / len(window_data)) * 100
            heavy_rain_days = (window_data['PRECTOTCORR'] > 10.0).sum()
            probabilities['heavy_rain_probability'] = (heavy_rain_days / len(window_data)) * 100
        
        if 'WS10M_MAX' in window_data.columns:
            windy_days = (window_data['WS10M_MAX'] > self.wind_threshold).sum()
            probabilities['high_wind_probability'] = (windy_days / len(window_data)) * 100
            probabilities['very_windy_probability'] = ((window_data['WS10M_MAX'] > 15.0).sum() / len(window_data)) * 100

        if dust_data is not None:
            dusty_days = (dust_data > 0.00002).sum() # Threshold for dusty conditions
            probabilities['dusty_probability'] = (dusty_days / len(window_data)) * 100

        if snowfall_data is not None:
            snowy_days = (snowfall_data > 0.1).sum() # Threshold for snowy conditions (e.g., > 0.1 kg/m^2/s)
            probabilities['snowy_probability'] = (snowy_days / len(window_data)) * 100

        if snow_depth_data is not None:
            deep_snow_days = (snow_depth_data > 0.1).sum() # Threshold for deep snow conditions (e.g., > 0.1 meters)
            probabilities['deep_snow_probability'] = (deep_snow_days / len(window_data)) * 100

        if 'T2M' in window_data.columns and 'RH2M' in window_data.columns:
            uncomfortable_days = ((window_data['T2M'] > 25) & (window_data['RH2M'] > 60)).sum() # Threshold for uncomfortable conditions
            probabilities['uncomfortable_conditions_probability'] = (uncomfortable_days / len(window_data)) * 100
        
        probabilities['data_points'] = len(window_data)
        probabilities['years_of_data'] = window_data['year'].nunique()
        probabilities['confidence'] = min(100, (len(window_data) / 30) * 100)
        
        return probabilities
    
    def analyze_trends(self, df, month, years_windows=[10, 20, 40]):
        if df is None or df.empty:
            return self._empty_trends()
        
        monthly_data = df[df['month'] == month].copy()
        if monthly_data.empty:
            return self._empty_trends()
        
        trends = {}
        for window in years_windows:
            trend_data = self._calculate_trend_for_window(monthly_data, window)
            if trend_data:
                trends[f'{window}_years'] = trend_data
            else:
                trends[f'{window}_years'] = self._empty_trend_data()
        
        return trends

    def _calculate_trend_for_window(self, monthly_data, years_window):
        current_year = 2023
        historical_cutoff = current_year - years_window
        
        historical_data = monthly_data[monthly_data['year'] < historical_cutoff]
        recent_data = monthly_data[monthly_data['year'] >= historical_cutoff]
        
        if len(historical_data) < 3 or len(recent_data) < 3:
            return self._empty_trend_data()

        trend_data = {}

        # Helper to get yearly data for sparklines
        def get_yearly_data(data, column, aggregation='mean'):
            if column not in data.columns:
                return None
            yearly = data.groupby('year')[column].agg(aggregation)
            return {str(k): v for k, v in yearly.to_dict().items()}

        if 'T2M' in monthly_data.columns:
            hist_temp = historical_data['T2M'].mean()
            recent_temp = recent_data['T2M'].mean()
            trend_data['temperature_trend'] = recent_temp - hist_temp
            trend_data['temperature_trend_description'] = f"{recent_temp - hist_temp:+.1f}°C"
            trend_data['temperature_sparkline'] = get_yearly_data(recent_data, 'T2M')

        if 'PRECTOTCORR' in monthly_data.columns:
            hist_precip = historical_data['PRECTOTCORR'].mean()
            recent_precip = recent_data['PRECTOTCORR'].mean()
            trend_data['precipitation_trend'] = recent_precip - hist_precip
            trend_data['precipitation_trend_description'] = f"{recent_precip - hist_precip:+.2f} mm/day"
            trend_data['precipitation_sparkline'] = get_yearly_data(recent_data, 'PRECTOTCORR')

        if 'T2M_MAX' in monthly_data.columns:
            hist_hot_days = (historical_data['T2M_MAX'] > self.temp_hot_threshold).sum() / len(historical_data.year.unique())
            recent_hot_days = (recent_data['T2M_MAX'] > self.temp_hot_threshold).sum() / len(recent_data.year.unique())
            trend_data['hot_days_trend'] = recent_hot_days - hist_hot_days
            trend_data['hot_days_trend_description'] = f"{recent_hot_days - hist_hot_days:+.1f} days/year"
            trend_data['hot_days_sparkline'] = get_yearly_data(recent_data[recent_data['T2M_MAX'] > self.temp_hot_threshold], 'T2M_MAX', 'count')

        if 'RH2M' in monthly_data.columns:
            hist_humidity = historical_data['RH2M'].mean()
            recent_humidity = recent_data['RH2M'].mean()
            trend_data['humidity_trend'] = recent_humidity - hist_humidity
            trend_data['humidity_trend_description'] = f"{recent_humidity - hist_humidity:+.1f}%"
            trend_data['humidity_sparkline'] = get_yearly_data(recent_data, 'RH2M')

        return trend_data
    
    def get_historical_stats(self, df, month):
        if df is None or df.empty:
            return self._empty_historical_stats()
        
        monthly_data = df[df['month'] == month]
        if monthly_data.empty:
            return self._empty_historical_stats()
        
        stats = {}
        
        if 'T2M' in monthly_data.columns:
            stats['avg_temperature'] = round(monthly_data['T2M'].mean(), 1)
            stats['record_low'] = round(monthly_data['T2M'].min(), 1)
            stats['record_high'] = round(monthly_data['T2M'].max(), 1)
        
        if 'PRECTOTCORR' in monthly_data.columns:
            stats['avg_precipitation'] = round(monthly_data['PRECTOTCORR'].mean(), 1)
            stats['max_daily_precipitation'] = round(monthly_data['PRECTOTCORR'].max(), 1)
        
        if 'WS10M' in monthly_data.columns:
            stats['avg_wind_speed'] = round(monthly_data['WS10M'].mean(), 1)
        
        return stats

    def _empty_trends(self):
        return {
            '10_years': self._empty_trend_data(),
            '20_years': self._empty_trend_data(),
            '40_years': self._empty_trend_data(),
        }

    def _empty_trend_data(self):
        return {
            'temperature_trend': None,
            'temperature_trend_description': 'N/A',
            'precipitation_trend': None,
            'precipitation_trend_description': 'N/A',
            'hot_days_trend': None,
            'hot_days_trend_description': 'N/A',
            'heat_wave_trend': None,
            'heat_wave_trend_description': 'N/A',
            'humidity_trend': None,
            'humidity_trend_description': 'N/A',
        }

    def _empty_historical_stats(self):
        return {
            'avg_temperature': None,
            'record_low': None,
            'record_high': None,
            'avg_precipitation': None,
            'max_daily_precipitation': None,
            'avg_wind_speed': None,
        }
    
    def _get_window_data(self, df, day_of_year, window_days):
        start_day = day_of_year - window_days
        end_day = day_of_year + window_days
        
        if start_day < 1:
            window_data = df[
                (df['day_of_year'] >= (365 + start_day)) |
                (df['day_of_year'] <= end_day)
            ]
        elif end_day > 365:
            window_data = df[
                (df['day_of_year'] >= start_day) |
                (df['day_of_year'] <= (end_day - 365))
            ]
        else:
            window_data = df[
                (df['day_of_year'] >= start_day) &
                (df['day_of_year'] <= end_day)
            ]
        
        return window_data
    
    def _empty_probabilities(self):
        return {
            'rain_probability': 0,
            'heavy_rain_probability': 0,
            'hot_temperature_probability': 0,
            'very_hot_probability': 0,
            'cold_temperature_probability': 0,
            'very_cold_probability': 0,
            'high_wind_probability': 0,
            'very_windy_probability': 0,
            'data_points': 0,
            'years_of_data': 0,
            'confidence': 0
        }
