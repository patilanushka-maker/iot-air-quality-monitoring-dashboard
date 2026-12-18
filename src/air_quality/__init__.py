"""IoT-Based Air Quality & Pollution Monitoring Dashboard package.

This package provides a beginner-friendly Python software simulation of
environmental air quality sensors (PM2.5, PM10, CO, CO2, Temperature, and
Humidity), along with data processing, AQI calculation, pollution alerts,
CSV-based historical storage, and a Streamlit visualization dashboard.

Note:
    All measurements in this project are software-simulated for educational
    and portfolio demonstration purposes and do not represent readings from
    physical IoT hardware sensors.
"""

__version__ = "0.1.0"

__all__ = [
    "app",
    "sensor_simulator",
    "data_processor",
    "aqi_calculator",
    "pollution_alerts",
    "data_manager",
]
