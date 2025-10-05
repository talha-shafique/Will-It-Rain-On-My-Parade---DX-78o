// Main JavaScript for Will It Rain On My Parade - NASA Space Apps Challenge 2025

let map;
let marker;
let currentResults = null;
let pollingInterval = null;

/**
 * Initialize the Leaflet map
 */
function initializeMap() {
    map = L.map('map').setView([40.7128, -74.0060], 4);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 18
    }).addTo(map);
    map.on('click', function(e) {
        const lat = e.latlng.lat.toFixed(6);
        const lng = e.latlng.lng.toFixed(6);
        document.getElementById('latitude').value = lat;
        document.getElementById('longitude').value = lng;
        if (marker) {
            map.removeLayer(marker);
        }
        marker = L.marker([lat, lng])
            .addTo(map)
            .bindPopup(`Selected Location<br>Lat: ${lat}<br>Lng: ${lng}`)
            .openPopup();
    });
}

/**
 * Initialize form handlers
 */
function initializeFormHandlers() {
    const form = document.getElementById('weatherForm');
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        analyzeWeather();
    });

    const latInput = document.getElementById('latitude');
    const lngInput = document.getElementById('longitude');

    function updateMarker() {
        const lat = parseFloat(latInput.value);
        const lng = parseFloat(lngInput.value);
        if (!isNaN(lat) && !isNaN(lng) && lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180) {
            if (marker) {
                map.removeLayer(marker);
            }
            marker = L.marker([lat, lng]).addTo(map);
            map.setView([lat, lng], 8);
        }
    }

    latInput.addEventListener('change', updateMarker);
    lngInput.addEventListener('change', updateMarker);

    document.getElementById('downloadCsv')?.addEventListener('click', downloadCsv);
    document.getElementById('downloadJson')?.addEventListener('click', downloadJson);
    
    // Time Series button handler
    document.getElementById('fetchTimeSeries')?.addEventListener('click', fetchTimeSeriesData);

    // Set default date to today
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('eventDate').value = today;
    
    // Set default coordinates (New York City)
    latInput.value = '40.7128';
    lngInput.value = '-74.0060';
    updateMarker();
}

/**
 * Fetch and display time series data
 */
async function fetchTimeSeriesData() {
    const latitude = parseFloat(document.getElementById('latitude').value);
    const longitude = parseFloat(document.getElementById('longitude').value);
    const parameter = document.getElementById('timeSeriesParam').value;

    if (isNaN(latitude) || isNaN(longitude) || !parameter) {
        showError('Please enter valid coordinates and select a parameter for time series.');
        return;
    }

    showLoadingModal(`Fetching ${parameter} time series data...`);

    try {
        const response = await fetch('/api/time_series', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                latitude: latitude,
                longitude: longitude,
                parameter: parameter,
                start_year: 1981, // Hardcoded for now, can be made dynamic
                end_year: 2023    // Hardcoded for now, can be made dynamic
            })
        });

        const result = await response.json();

        if (result.success) {
            createTimeSeriesChart(result.data, parameter);
        } else {
            showError(result.error || 'Failed to fetch time series data.');
        }
    } catch (error) {
        console.error('Error fetching time series:', error);
        showError('Network error or failed to fetch time series data.');
    } finally {
        hideLoadingModal();
    }
}

/**
 * Create time series chart
 */
function createTimeSeriesChart(data, parameter) {
    const dates = data.map(item => item.date);
    const values = data.map(item => item[parameter]);

    const trace = {
        x: dates,
        y: values,
        mode: 'lines',
        type: 'scatter',
        name: parameter
    };

    const layout = {
        title: `Historical ${parameter} Time Series`,
        xaxis: { title: 'Date' },
        yaxis: { title: parameter },
        responsive: true
    };

    Plotly.newPlot('timeSeriesChart', [trace], layout);
}

/**
 * Analyze weather probabilities by submitting a task
 */
async function analyzeWeather() {
    const latitude = parseFloat(document.getElementById('latitude').value);
    const longitude = parseFloat(document.getElementById('longitude').value);
    const date = document.getElementById('eventDate').value;
    const locationName = document.getElementById('locationInput').value || `${latitude.toFixed(2)}, ${longitude.toFixed(2)}`;

    if (!validateInputs(latitude, longitude, date)) {
        return;
    }

    showLoadingModal("Submitting analysis task...");

    try {
        const response = await fetch('/api/weather_analysis', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                latitude: latitude,
                longitude: longitude,
                date: date,
                location_name: locationName
            })
        });

        const data = await response.json();

        if (data.success && data.task_id) {
            showLoadingModal("Analysis in progress... Please wait.");
            pollTaskStatus(data.task_id);
        } else {
            hideLoadingModal();
            showError(data.error || 'Failed to submit analysis task');
        }

    } catch (error) {
        hideLoadingModal();
        console.error('Error:', error);
        showError('Network error. Please check your connection and try again.');
    }
}

/**
 * Poll for the status of the analysis task
 */
function pollTaskStatus(taskId) {
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }

    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/weather_analysis/${taskId}`);
            const result = await response.json();

            if (result.status === 'completed' || result.success) {
                clearInterval(pollingInterval);
                hideLoadingModal();
                currentResults = result;
                displayResults(result);
                showResultsSection();
            } else if (result.status === 'failed') {
                clearInterval(pollingInterval);
                hideLoadingModal();
                showError(result.error || 'Analysis failed. Please try again.');
            } else {
                // Task is still running, continue polling
                console.log("Polling for task status...");
            }
        } catch (error) {
            clearInterval(pollingInterval);
            hideLoadingModal();
            console.error('Polling Error:', error);
            showError('Error checking analysis status. Please try again.');
        }
    }, 10000); // Poll every 10 seconds
}

/**
 * Validate form inputs
 */
function validateInputs(latitude, longitude, date) {
    if (isNaN(latitude) || latitude < -90 || latitude > 90) {
        showError('Please enter a valid latitude between -90 and 90 degrees');
        return false;
    }
    if (isNaN(longitude) || longitude < -180 || longitude > 180) {
        showError('Please enter a valid longitude between -180 and 180 degrees');
        return false;
    }
    if (!date) {
        showError('Please select an event date');
        return false;
    }
    const selectedDate = new Date(date);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    if (selectedDate < today) {
        showError('Please select a future date for your event');
        return false;
    }
    return true;
}

/**
 * Display weather analysis results
 */
function displayResults(data) {
    const { location, probabilities, trends, historical_stats } = data;
    updateResultsSummary(location, probabilities);
    updateProbabilityCards(probabilities);
    createProbabilityChart(probabilities);
    createHistoricalStatsDisplay(historical_stats);
    createClimatetrendsDisplay(trends);
}

/**
 * Update results summary
 */
function updateResultsSummary(location, probabilities) {
    const summary = document.getElementById('resultsSummary');
    const confidence = probabilities.confidence || 0;
    const confidenceText = getConfidenceText(confidence);
    const highestRisk = getHighestRisk(probabilities);
    summary.innerHTML = `
        <div class="row">
            <div class="col-md-8">
                <h5><i class="fas fa-map-marker-alt"></i> ${location.name}</h5>
                <p><strong>Event Date:</strong> ${location.date}</p>
                <p><strong>Weather Outlook:</strong> ${getWeatherDescription(probabilities)}</p>
                <p><strong>Highest Risk:</strong> ${highestRisk}</p>
            </div>
            <div class="col-md-4 text-end">
                <div class="confidence-display">
                    <small class="text-muted">Data Confidence</small><br>
                    <span class="badge bg-${getConfidenceBadgeColor(confidence)} fs-6">${confidenceText}</span><br>
                    <small class="text-muted">${probabilities.years_of_data} years of data</small>
                </div>
            </div>
        </div>
    `;
}

/**
 * Update probability cards
 */
function updateProbabilityCards(probabilities) {
    document.getElementById('rainProb').textContent = formatProbability(probabilities.rain_probability);
    document.getElementById('heavyRainProb').textContent = `Heavy rain: ${formatProbability(probabilities.heavy_rain_probability)}`;
    document.getElementById('hotProb').textContent = formatProbability(probabilities.hot_temperature_probability);
    document.getElementById('veryHotProb').textContent = `Extreme heat: ${formatProbability(probabilities.very_hot_probability)}`;
    document.getElementById('coldProb').textContent = formatProbability(probabilities.cold_temperature_probability);
    document.getElementById('veryColdProb').textContent = `Extreme cold: ${formatProbability(probabilities.very_cold_probability)}`;
    document.getElementById('windProb').textContent = formatProbability(probabilities.high_wind_probability);
    document.getElementById('veryWindyProb').textContent = `Very windy: ${formatProbability(probabilities.very_windy_probability)}`;

    if (probabilities.dusty_probability !== undefined) {
        document.getElementById('dustyProb').textContent = formatProbability(probabilities.dusty_probability);
        document.getElementById('dustyProbCard').style.display = 'block';
    } else {
        document.getElementById('dustyProbCard').style.display = 'none';
    }

    if (probabilities.snowy_probability !== undefined) {
        document.getElementById('snowyProb').textContent = formatProbability(probabilities.snowy_probability);
        document.getElementById('snowyProbCard').style.display = 'block';
    } else {
        document.getElementById('snowyProbCard').style.display = 'none';
    }

    if (probabilities.deep_snow_probability !== undefined) {
        document.getElementById('deepSnowProb').textContent = formatProbability(probabilities.deep_snow_probability);
        document.getElementById('deepSnowProbCard').style.display = 'block';
    } else {
        document.getElementById('deepSnowProbCard').style.display = 'none';
    }

    if (probabilities.uncomfortable_conditions_probability !== undefined) {
        document.getElementById('uncomfortableProb').textContent = formatProbability(probabilities.uncomfortable_conditions_probability);
        document.getElementById('uncomfortableProbCard').style.display = 'block';
    } else {
        document.getElementById('uncomfortableProbCard').style.display = 'none';
    }
}

/**
 * Create probability overview chart
 */
function createProbabilityChart(probabilities) {
    const data = [{
        type: 'bar',
        x: ['Rain', 'Hot', 'Cold', 'Windy', 'Dusty', 'Snowy'],
        y: [
            probabilities.rain_probability || 0,
            probabilities.hot_temperature_probability || 0,
            probabilities.cold_temperature_probability || 0,
            probabilities.high_wind_probability || 0,
            probabilities.dusty_probability || 0,
            probabilities.snowy_probability || 0
        ],
        marker: {
            color: [
                '#1d6a96', // Rain
                '#d65a31', // Hot
                '#4a8d9e', // Cold
                '#a8d8ea', // Windy
                '#f0a500', // Dusty
                '#e8e8e8'  // Snowy
            ],
            line: {
                color: '#222831',
                width: 1
            }
        },
        hoverinfo: 'y',
        text: [
            formatProbability(probabilities.rain_probability),
            formatProbability(probabilities.hot_temperature_probability),
            formatProbability(probabilities.cold_temperature_probability),
            formatProbability(probabilities.high_wind_probability),
            formatProbability(probabilities.dusty_probability),
            formatProbability(probabilities.snowy_probability)
        ].map(t => `<b>${t}</b>`),
        textposition: 'outside',
        cliponaxis: false,
    }];

    const layout = {
        title: {
            text: '<b>Weather Event Probabilities</b>',
            font: {
                family: 'Arial, sans-serif',
                size: 22,
                color: '#393e46'
            }
        },
        xaxis: {
            tickfont: {
                family: 'Arial, sans-serif',
                size: 14,
                color: '#393e46'
            }
        },
        yaxis: {
            title: {
                text: 'Probability (%)',
                font: {
                    family: 'Arial, sans-serif',
                    size: 16
                }
            },
            range: [0, 100],
            gridcolor: '#eeeeee',
            zerolinecolor: '#dddddd'
        },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        showlegend: false,
        margin: { t: 60, b: 60, l: 60, r: 30 },
        hoverlabel: {
            bgcolor: '#222831',
            font: {
                color: 'white',
                size: 14
            }
        }
    };

    const config = {
        responsive: true,
        displayModeBar: false
    };

    Plotly.newPlot('probabilityChart', data, layout, config);
}

function createHistoricalStatsDisplay(stats) {
    const container = document.getElementById('historicalStats');

    if (!stats || stats.avg_temperature === null) {
        container.innerHTML = '<p class="text-muted">No historical statistics available</p>';
        return;
    }

    // Calculate marker position
    const range = stats.record_high - stats.record_low;
    const avgPosition = range === 0 ? 50 : ((stats.avg_temperature - stats.record_low) / range) * 100;

    const html = `
        <div class="stat-visual">
            <h6 class="text-center"><b>Historical Temperature Range (°C)</b></h6>
            <div class="stat-bar">
                <div class="stat-bar-range"></div>
                <div class="stat-bar-marker" style="left: ${avgPosition}%;"></div>
            </div>
            <div class="stat-footer">
                <span>Record Low: ${stats.record_low}°</span>
                <span class="avg-value">Avg: ${stats.avg_temperature}°</span>
                <span>Record High: ${stats.record_high}°</span>
            </div>
        </div>
        <hr>
        <div class="row text-center mt-4">
            <div class="col">
                <i class="fas fa-cloud-rain fa-2x text-primary mb-2"></i>
                <div class="stat-label d-block">Avg. Daily Precipitation</div>
                <div class="stat-value fs-4">${stats.avg_precipitation} mm</div>
            </div>
            <div class="col">
                <i class="fas fa-cloud-showers-heavy fa-2x text-info mb-2"></i>
                <div class="stat-label d-block">Record Daily Precipitation</div>
                <div class="stat-value fs-4">${stats.max_daily_precipitation} mm</div>
            </div>
        </div>
    `;

    container.innerHTML = html;
}

/**
 * Create climate trends display with sparklines
 */
function createClimatetrendsDisplay(trends) {
    const container = document.getElementById('climateTrends');
    
    if (!trends || Object.keys(trends).length === 0) {
        container.innerHTML = '<p class="text-muted">No climate trend data available</p>';
        return;
    }
    
    let html = '';
    const trendMetrics = {
        temperature: { label: 'Temperature', icon: 'fa-thermometer-half' },
        precipitation: { label: 'Precipitation', icon: 'fa-cloud-rain' },
        hot_days: { label: 'Hot Days', icon: 'fa-sun' },
        humidity: { label: 'Humidity', icon: 'fa-water' }
    };

    for (const year_window in trends) {
        const trendData = trends[year_window];
        html += `<h5 class="mt-4"><b>${year_window.replace('_', ' ')} Trends</b></h5>`;
        html += '<div class="trend-container">';

        for (const metric in trendMetrics) {
            const trendKey = `${metric}_trend`;
            const descKey = `${metric}_trend_description`;
            const sparklineKey = `${metric}_sparkline`;

            if (trendData[descKey] && trendData[descKey] !== 'N/A') {
                const sparklineId = `sparkline-${metric}-${year_window}`;
                const trendValue = trendData[trendKey];
                const trendClass = getTrendClass(trendValue);

                html += `
                    <div class="trend-card">
                        <div class="trend-info">
                            <div class="trend-label"><i class="fas ${trendMetrics[metric].icon} ${trendClass} me-2"></i>${trendMetrics[metric].label}</div>
                            <div class="trend-value ${trendClass}">${trendData[descKey]}</div>
                        </div>
                        <div class="trend-sparkline" id="${sparklineId}"></div>
                    </div>
                `;
            }
        }
        html += '</div>';
    }
    container.innerHTML = html;

    // Now, render the sparklines
    for (const year_window in trends) {
        const trendData = trends[year_window];
        for (const metric in trendMetrics) {
            const sparklineKey = `${metric}_sparkline`;
            if (trendData[sparklineKey]) {
                const sparklineId = `sparkline-${metric}-${year_window}`;
                renderSparkline(sparklineId, trendData[sparklineKey], getTrendClass(trendData[`${metric}_trend`]));
            }
        }
    }
}

/**
 * Renders a single sparkline chart using Plotly
 */
function renderSparkline(elementId, sparklineData, trendClass) {
    if (!sparklineData) return;

    const years = Object.keys(sparklineData);
    const values = Object.values(sparklineData);

    const lineColor = trendClass === 'trend-up' ? '#dc3545' : (trendClass === 'trend-down' ? '#28a745' : '#6c757d');

    const trace = {
        x: years,
        y: values,
        type: 'scatter',
        mode: 'lines',
        line: { 
            color: lineColor,
            width: 2
        },
        hoverinfo: 'none'
    };

    const layout = {
        showlegend: false,
        xaxis: { visible: false },
        yaxis: { visible: false },
        margin: { t: 5, b: 5, l: 5, r: 5 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)'
    };

    Plotly.newPlot(elementId, [trace], layout, { staticPlot: true, responsive: true });
}

/**
 * Utility functions
 */
function formatProbability(prob) {
    if (prob === undefined || prob === null || prob < 0) return 'N/A';
    if (prob < 0.1) return '< 0.1%';
    if (prob > 99.9) return '> 99.9%';
    return `${prob.toFixed(1)}%`;
}

function getConfidenceText(confidence) {
    if (confidence >= 90) return 'Very High';
    if (confidence >= 70) return 'High';
    if (confidence >= 50) return 'Moderate';
    if (confidence >= 30) return 'Low';
    return 'Very Low';
}

function getConfidenceBadgeColor(confidence) {
    if (confidence >= 70) return 'success';
    if (confidence >= 50) return 'warning';
    return 'danger';
}

function getWeatherDescription(probabilities) {
    const descriptions = [];
    if ((probabilities.rain_probability || 0) > 70) descriptions.push('very likely to rain');
    else if ((probabilities.rain_probability || 0) > 40) descriptions.push('possible rain');
    if ((probabilities.hot_temperature_probability || 0) > 50) descriptions.push('likely to be hot');
    if ((probabilities.cold_temperature_probability || 0) > 50) descriptions.push('likely to be cold');
    if ((probabilities.high_wind_probability || 0) > 50) descriptions.push('likely to be windy');
    return descriptions.length > 0 ? 'Expect ' + descriptions.join(', ') : 'Generally pleasant weather conditions expected';
}

function getHighestRisk(probabilities) {
    const risks = {
        'Rain': probabilities.rain_probability || 0,
        'Hot Weather': probabilities.hot_temperature_probability || 0,
        'Cold Weather': probabilities.cold_temperature_probability || 0,
        'High Winds': probabilities.high_wind_probability || 0
    };
    let highestRisk = 'Low risk conditions';
    let highestProb = 0;
    for (const [risk, prob] of Object.entries(risks)) {
        if (prob > highestProb) {
            highestProb = prob;
            highestRisk = `${risk} (${formatProbability(prob)})`;
        }
    }
    return highestProb > 20 ? highestRisk : 'Low risk conditions';
}

function getTrendClass(trendValue) {
    if (trendValue > 0.1) return 'trend-up';
    if (trendValue < -0.1) return 'trend-down';
    return 'trend-stable';
}

function showResultsSection() {
    document.getElementById('resultsSection').style.display = 'block';
    document.getElementById('resultsSection').scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start' 
    });
}

let loadingModalInstance;

/**
 * Initialize the loading modal
 */
function initializeModal() {
    const loadingModalEl = document.getElementById('loadingModal');
    if (loadingModalEl) {
        loadingModalInstance = new bootstrap.Modal(loadingModalEl);
    }
}

/**
 * Show the loading modal with a specific message
 */
function showLoadingModal(message) {
    const loadingMessageEl = document.getElementById('loadingMessage');
    if (loadingMessageEl) {
        loadingMessageEl.textContent = message;
    }
    if (loadingModalInstance) {
        loadingModalInstance.show();
    }
}

/**
 * Hide the loading modal
 */
function hideLoadingModal() {
    if (loadingModalInstance) {
        loadingModalInstance.hide();
    }
}

function showError(message) {
    alert('Error: ' + message);
}

/**
 * Download functions
 */
function downloadCsv() {
    if (!currentResults) {
        showError('No data available to download');
        return;
    }
    fetch('/api/download_data', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(currentResults)
    })
    .then(response => response.blob())
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `weather_analysis_${currentResults.location.name.replace(/\s+/g, '_')}_${currentResults.location.date}.csv`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    })
    .catch(error => {
        console.error('Error:', error);
        showError('Failed to download CSV file');
    });
}

function downloadJson() {
    if (!currentResults) {
        showError('No data available to download');
        return;
    }
    const dataStr = JSON.stringify(currentResults, null, 2);
    const blob = new Blob([dataStr], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `weather_analysis_${currentResults.location.name.replace(/\s+/g, '_')}_${currentResults.location.date}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
}

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    initializeMap();
    initializeFormHandlers();
    initializeModal();
});