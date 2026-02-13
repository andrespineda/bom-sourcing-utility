# BOM Sourcing Utility

A Python utility to automatically source electronic components from Digi-Key, Mouser, and JLCPCB for PCB assembly. The program takes a BOM CSV file with basic component information and populates manufacturer details, part numbers, descriptions, datasheets, and JLCPCB LCSC part numbers.

## Features

- **Automatic Component Sourcing**: Search for components across multiple suppliers (Digi-Key, Mouser, JLCPCB)
- **JLCPCB Integration**: Full support for JLCPCB parts search using both official API and free JLCSearch API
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

### Digi-Key API (Optional)

Digi-Key and Mouser are optional for JLCPCB-only sourcing. If you want to use them:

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

### Mouser API (Optional)

1. Go to [Mouser API](https://api.mouser.com/)
2. Sign up for a free API key
3. Add it to `config.json`:
   ```json
   {
     "mouser_api_key": "your_mouser_api_key_here"
   }
   ```

### JLCPCB API

You have two options for JLCPCB parts search:

#### Option 1: Free JLCSearch API (Recommended)

The utility includes built-in support for the **JLCSearch API** - a free, public API for searching JLCPCB's parts database. No API key required!

Simply leave the `jlcpcb_api_key` field empty in your `config.json`:

```json
{
  "jlcpcb_api_key": ""
}
```

#### Option 2: Official JLCPCB API

If you have applied for and received a JLCPCB API key:

1. Get your API key from JLCPCB's [API Documentation](https://api.jlcpcb.com/docs/start)
2. Add it to `config.json`:
   ```json
   {
     "jlcpcb_api_key": "your_jlcpcb_api_key_here"
   }
   ```

**Note**: If the official API fails, the utility will automatically fall back to JLCSearch.

### Complete config.json Example

```json
{
  "digikey_client_id": "YOUR_DIGIKEY_CLIENT_ID",
  "digikey_client_secret": "YOUR_DIGIKEY_CLIENT_SECRET",
  "mouser_api_key": "YOUR_MOUSER_API_KEY",
  "jlcpcb_api_key": ""
}
```

## Usage

### Basic Usage

```bash
python bom_sourcing.py path/to/your/bom.csv
```

### With Custom Config File

```bash
python bom_sourcing.py path/to/your/bom.csv --config my_config.json
```

### How It Works

The utility uses a smart search strategy:

1. **First**: Checks if an LCSC part already exists in the BOM
2. **Second**: Searches JLCPCB directly by value and footprint
3. **Third**: If JLCPCB found, looks up manufacturer details from Digi-Key/Mouser
4. **Fourth**: If JLCPCB not found, searches Digi-Key and Mouser
5. **Fifth**: Tries to find JLCPCB equivalents for Digi-Key/Mouser parts

This approach ensures you get LCSC parts whenever possible for easier PCB assembly.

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
| LCSC Part # | No | If populated, JLCPCB search uses this part number |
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

## JLCPCB API Details

### Free JLCSearch API

The utility uses the JLCSearch API (provided by tscircuit) which offers:
- Access to over 1.5 million JLCPCB parts
- Real-time inventory and pricing
- No API key required
- Free for all users

**API Endpoint**: `https://jlcsearch.tscircuit.com/components/list.json`

### Official JLCPCB API

The official API provides:
- Direct access to JLCPCB's parts database
- Guaranteed data accuracy
- Rate limits based on your API tier

**Documentation**: [https://api.jlcpcb.com/docs/start](https://api.jlcpcb.com/docs/start)

## Logging

The utility provides detailed logging:

```
2026-02-12 10:00:00 - INFO - Processing BOM file: Apollo4_SE_bom.csv
2026-02-12 10:00:00 - INFO - Output will be: ...\Apollo4_SE_bom_sourced.csv
2026-02-12 10:00:00 - INFO - JLCPCB API: JLCSearch (free)
2026-02-12 10:00:01 - INFO - [1/25] Processing component...
2026-02-12 10:00:01 - INFO - Sourcing R10,R11: 100K, footprint: 0402
2026-02-12 10:00:01 - INFO -   Searching JLCPCB...
2026-02-12 10:00:02 - INFO -   Found JLCPCB LCSC part: C106224
2026-02-12 10:00:02 - INFO -   Searching Digi-Key for manufacturer details...
2026-02-12 10:00:04 - INFO -   Found manufacturer: YAGEO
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

### JLCPCB Search Not Working

- If using the free JLCSearch API, no key is needed - leave it empty
- If using the official API, verify your API key is valid
- The utility automatically falls back to JLCSearch if the official API fails

### No Parts Found

- Verify the component value format (e.g., "100K" not "100 k")
- Check that the footprint/case code is correct
- Some components may not be available through the APIs

### Rate Limiting

If you hit rate limits, consider:
- Adding delays between requests
- Implementing a request queue
- Using API caching for repeated searches

## Resources

- [JLCPCB API Documentation](https://api.jlcpcb.com/docs/start)
- [Digi-Key Developers](https://developer.digikey.com/)
- [Mouser API](https://api.mouser.com/)
- [JLCSearch API Documentation](https://docs.tscircuit.com/web-apis/jlcsearch-api)

## License

This project is provided as-is for educational and personal use.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
