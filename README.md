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
   pip install selenium requests beautifulsoup4 lxml python-dotenv
   ```
3. Download ChromeDriver from https://chromedriver.chromium.org/ and ensure it's in your PATH

## Setup

1. Create a `.env` file in the project directory with:
   ```
   WEATHER_URL=https://www.weatherlink.com/embeddablePage/show/091a5b18dc8a4a49b65a736db60f310c/summary
   ```

2. The default URL is already embedded in the code as a fallback.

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

## Integration with Home Assistant

To use this data with Home Assistant:
1. Install the SQLite database sensor in Home Assistant
2. Configure a sensor to read from the database
3. Create templates or use the database integration to display the data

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
