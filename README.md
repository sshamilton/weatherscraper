# Weather Scraper for Davis VP2 Station

This project provides a solution to pull weather data from a Davis VP2 weather station webpage and save it to a SQLite database.

## Features

- Scrapes weather data from Davis VP2 station webpage
- Stores data in SQLite database
- Includes wind chill, soil temperatures, and all standard weather parameters
- Ready for integration with Home Assistant

## Installation

1. Install Python 3.x
2. Install required packages:
   ```bash
   pip install selenium requests beautifulsoup4 lxml python-dotenv paho-mqtt
   ```
3. Download ChromeDriver from https://chromedriver.chromium.org/ and ensure it's in your PATH

## Setup

1. Copy `.env.example` to `.env` and fill in your station URL and MQTT credentials:
   ```
   WEATHER_URL=https://www.weatherlink.com/embeddablePage/show/091a5b18dc8a4a49b65a736db60f310c/summary
   MQTT_BROKER=192.168.1.95
   MQTT_PORT=1883
   MQTT_USERNAME=your_mqtt_username
   MQTT_PASSWORD=your_mqtt_password
   ```

## Usage

1. Run the scraper:
   ```bash
   python weather_scraper.py
   ```

2. The data will be stored in weather_data.db

## Database Structure

The SQLite database contains a table called `weather_data` with the following columns:
- id: Unique identifier
- timestamp: Date and time of data collection
- temperature: Temperature in Fahrenheit
- humidity: Relative humidity percentage
- pressure: Barometric pressure in inches of mercury
- wind_speed: Wind speed in mph
- wind_direction: Wind direction in degrees
- rainfall: Rainfall accumulation in inches
- uv_index: UV index
- solar_radiation: Solar radiation in W/m²
- soil_temp_1: Soil temperature sensor 1 in Fahrenheit
- soil_temp_2: Soil temperature sensor 2 in Fahrenheit
- soil_temp_3: Soil temperature sensor 3 in Fahrenheit
- soil_temp_4: Soil temperature sensor 4 in Fahrenheit
- wind_chill: Wind chill temperature in Fahrenheit

## Integration with Home Assistant (MQTT Auto-Discovery)

`weather_scraper.py` automatically publishes Home Assistant MQTT Discovery configs and a retained JSON state payload via `mqtt_publisher.py` on every run:

- **Discovery topics**: `homeassistant/sensor/davis_vp2/<sensor_key>/config` (retained)
- **State topic**: `weather/davis_vp2/state` (retained JSON)
- **Device**: Appears under **Settings → Devices & Services → MQTT** as **Davis VP2**, creating entities such as `sensor.davis_vp2_temperature`, `sensor.davis_vp2_humidity`, `sensor.davis_vp2_barometric_pressure`, `sensor.davis_vp2_wind_chill`, `sensor.davis_vp2_soil_temperature_1`–`4`, etc.
- **Expiration**: Sensors automatically become `unavailable` if no update arrives within `MQTT_EXPIRE_AFTER` seconds (default `3600`, i.e., 1 hour).

### Testing MQTT without running Selenium

Preview the exact discovery and state payloads without connecting to the broker:
```bash
/home/stephen/venv/bin/python3 mqtt_publisher.py --dry-run
```

Publish the latest scraped row from SQLite directly to Home Assistant to verify credentials and discovery:
```bash
/home/stephen/venv/bin/python3 mqtt_publisher.py
```

## Important Notes

1. The webpage uses JavaScript to dynamically load weather data
2. This implementation uses Selenium with a headless browser to fully render the JavaScript
3. The URL is now configurable through the `.env` file
4. For production use, you may want to implement proper error handling and data validation

## Future Improvements

1. Implement proper error handling for network issues and timeouts
2. Add configuration file support for URL and database settings
3. Implement data validation and sanitization
4. Add logging and monitoring capabilities
5. Create a scheduled task (cron job) to run the scraper periodically

## License

MIT License
