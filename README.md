# Will It Rain On My Parade?

![Project Poster](Assets/poster.png)

**A NASA Space Apps Challenge 2025 Project**

This application helps you plan outdoor events by providing weather probability forecasts based on decades of NASA satellite observations. Unlike traditional weather forecasts that predict conditions a few days ahead, our tool uses historical patterns to estimate the likelihood of various weather conditions months in advance.

## Description

"Will It Rain On My Parade?" is a Flask-based web application that provides weather probability forecasts for any location on Earth. Users can select a location and date to get a detailed analysis of the likelihood of rain, extreme temperatures, high winds, and other weather phenomena. The application uses the NASA POWER, MERRA-2, and GLDAS datasets to provide its forecasts.

The application is designed to be user-friendly, with an interactive map for location selection and clear, easy-to-understand visualizations of the weather probabilities. The results can be downloaded in CSV and JSON formats for further analysis.

## Project Tree

```
D:\Hackathons\NASA Space App Challenge\NASA
├── .env
├── .env.template
├── .netrc
├── app.py
├── config.py
├── README.md
├── requirements.txt
├── data
│   ├── nasa_api.py
│   ├── weather_analysis.py
│   └── __init__.py
├── static
│   ├── css
│   │   └── style.css
│   └── js
│       └── main.js
├── templates
│   ├── base.html
│   └── index.html
└── utils
    ├── helpers.py
    └── __init__.py
```

## Features

-   **Weather Probabilities:** Get weather probabilities based on 40+ years of NASA POWER data.
-   **Interactive Map:** Select your event location using an interactive map.
-   **Climate Trend Analysis:** Analyze climate trends for your selected location.
-   **Downloadable Results:** Download your weather analysis results in CSV and JSON formats.
-   **Global Coverage:** Get weather forecasts for any location on Earth.
-   **High-Resolution Data:** The application uses high-resolution data (0.5° x 0.625°) for accurate forecasts.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/your-repository.git
    ```
2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    ```
3.  **Activate the virtual environment:**
    -   **Windows:**
        ```bash
        venv\Scripts\activate
        ```
    -   **macOS/Linux:**
        ```bash
        source venv/bin/activate
        ```
4.  **Install the required packages:**
    ```bash
    pip install -r requirements.txt
    ```
5.  **Create a `.env` file** and add your NASA API credentials:
    ```
    NASA_USERNAME=your-nasa-username
    NASA_PASSWORD=your-nasa-password
    ```

## Usage

1.  **Run the application:**
    ```bash
    python app.py
    ```
2.  **Open your web browser** and go to `http://127.0.0.1:5000/`.
3.  **Select a location** on the map or enter the latitude and longitude manually.
4.  **Select an event date.**
5.  **Click the "Analyze Weather Probabilities" button** to get the weather forecast.

## Contact

-   **Talha Shafique**
-   **talha.shafique126@gmail.com**