# BOM Sourcing Utility

A Python utility to automatically source electronic components from Digi-Key, Mouser, and JLCPCB for PCB assembly. The program takes a BOM CSV file with basic component information and populates manufacturer details, part numbers, descriptions, datasheets, and JLCPCB LCSC part numbers.

## Features

- **Automatic Component Sourcing**: Search for components across multiple suppliers (Digi-Key, Mouser, JLCPCB)
- **Smart Part Selection**: Selects parts with the largest stock quantity at the lowest unit price
- **Footprint Matching**: Matches components based on value and metric footprint (0201, 0402, 0603, etc.)
- **Component Type Detection**: Automatically detects resistor, capacitor, inductor, and other component types
- **Stock Awareness**: Skips parts with 0 stock and searches for alternatives
- **CSV Output**: Generates sourced BOM with `_sourced` appended to filename
- **Progress Tracking**: Displays detailed progress and summary statistics

## Installation

1. Clone or download this repository
2. Install Python dependencies:

```bash
pip install -r requirements.txt
```

## API Key Setup

### Digi-Key API

1. Go to [Digi-Key Developers](https://developer.digikey.com/)
2. Create an account and register an application
3. Get your `Client ID` and `Client Secret`
4. Add them to `config.json`:
   ```json
   {
     "digikey_client_id": "your_client_id_here",
     "digikey_client_secret": "your_client_secret_here"
   }
   ```

### Mouser API

1. Go to [Mouser API](https://api.mouser.com/)
2. Sign up for a free API key
3. Add it to `config.json`:
   ```json
   {
     "mouser_api_key": "your_mouser_api_key_here"
   }
   ```

### JLCPCB Parts

JLCPCB does not have a public API. The utility includes a placeholder for JLCPCB parts search. You have several options:

1. **Use the LCSC Parts Database**: Download the LCSC parts database from JLCPCB and integrate it
2. **Web Scraping**: Implement web scraping (may violate ToS)
3. **Manual Entry**: Leave JLCPCB fields blank and fill them manually

## Usage

### Basic Usage

```bash
python bom_sourcing.py path/to/your/bom.csv
```

### With Custom Config File

```bash
python bom_sourcing.py path/to/your/bom.csv --config my_config.json
```

## Input BOM Format

The utility expects a CSV file with the following columns:

| Column | Required | Description |
|--------|----------|-------------|
| Reference | Yes | Component reference designator (R1, C2, etc.) |
| Value | Yes | Component value (10K, 1uF, 2.2nH, etc.) |
| Footprint | Recommended | PCB footprint (e.g., SMT_0402_1005Metric) |
| CASE CODE (METRIC) | Recommended | Metric case code (0402, 0603, etc.) |
| Manufacturer_Name | No | If populated, component is skipped |
| Manufacturer_Part_Number | No | If populated, component is skipped |
| Description | No | Component description |
| Datasheet | No | Datasheet URL |
| Exclude from BOM | No | If populated, component is skipped |

### Example Input Row

```csv
Reference,Value,Footprint,CASE CODE (METRIC),Manufacturer_Name,Manufacturer_Part_Number
R10,R11,100K,SMT_0402_1005Metric,0402,,
```

## Output

The utility creates a new file with `_sourced` appended to the original filename:

```
Apollo4_SE_bom.csv -> Apollo4_SE_bom_sourced.csv
```

The output file contains all original columns plus populated:

- `Manufacturer_Name`: Component manufacturer
- `Manufacturer_Part_Number`: Manufacturer part number
- `Description`: Component description
- `Datasheet`: Datasheet URL
- `LCSC Part #`: JLCPCB LCSC part number (if found)
- `JLCPCB Part #`: Same as LCSC Part #

### Example Output Row

```csv
Reference,Value,Footprint,Manufacturer_Name,Manufacturer_Part_Number,Description,Datasheet,LCSC Part #,JLCPCB Part #
R10,R11,100K,SMT_0402_1005Metric,YAGEO,RC0402FR-07100KL,"RES 100K OHM 1% 1/16W 0402",https://datasheet...,C106224,C106224
```

## Component Selection Logic

The utility selects components based on:

1. **Stock Availability**: Only considers parts with stock > 0
2. **Stock Quantity**: Prefers parts with higher stock quantities
3. **Price**: Among parts with similar stock, selects lowest unit price
4. **Fallback**: If no in-stock parts, returns the first available option

## Supported Component Types

- Resistors
- Capacitors
- Inductors
- Diodes
- LEDs
- Transistors
- ICs
- Connectors
- Oscillators
- Switches

## Logging

The utility provides detailed logging:

```
2026-02-12 10:00:00 - INFO - Processing BOM file: Apollo4_SE_bom.csv
2026-02-12 10:00:01 - INFO - [1/25] Processing component...
2026-02-12 10:00:01 - INFO - Sourcing C4,C5,C6,C7,C17,C22,C23,C24,C25: 1uF, footprint: 0201
2026-02-12 10:00:01 - INFO -   Searching Digi-Key...
2026-02-12 10:00:03 - INFO -   Found JLCPCB LCSC part: C181054
```

## Example Output Summary

```
============================================================
BOM sourcing complete!
Parts found: 23
Parts not found: 2
Output file: C:\Path\To\Apollo4_SE_bom_sourced.csv
============================================================
```

## Troubleshooting

### "Configuration file 'config.json' not found"

Make sure `config.json` exists in the same directory as `bom_sourcing.py` with your API keys.

### API Authentication Errors

- Verify your API keys are correct
- Check that your API subscription is active
- Ensure you have the required API permissions

### No Parts Found

- Verify the component value format (e.g., "100K" not "100 k")
- Check that the footprint/case code is correct
- Some components may not be available through the APIs

### Rate Limiting

If you hit rate limits, consider:
- Adding delays between requests
- Implementing a request queue
- Using API caching for repeated searches

## License

This project is provided as-is for educational and personal use.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
