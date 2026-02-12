"""
BOM Sourcing Utility
Automatically sources electronic components from Digi-Key, Mouser, and JLCPCB
"""

import csv
import json
import re
import requests
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ComponentInfo:
    """Data class for component information"""
    manufacturer: str = ""
    part_number: str = ""
    description: str = ""
    datasheet: str = ""
    lcsc_part: str = ""  # JLCPCB LCSC part number
    stock_quantity: int = 0
    unit_price: float = 0.0


class BOMSourcingUtility:
    """Main class for BOM sourcing operations"""

    def __init__(self, config_file: str = "config.json"):
        """Initialize the BOM sourcing utility with configuration"""
        self.config = self._load_config(config_file)
        self.parts_found = 0
        self.parts_not_found = 0

        # API endpoints
        self.digikey_api_base = "https://api.digikey.com"
        self.mouser_api_base = "https://api.mouser.com/api/v1"
        self.jlcpcb_parts_url = "https://jlcpcb.com/parts/componentSearch"

    def _load_config(self, config_file: str) -> dict:
        """Load API configuration from file"""
        config_path = Path(__file__).parent / config_file
        if not config_path.exists():
            raise FileNotFoundError(
                f"Configuration file '{config_file}' not found. "
                f"Please create it with your API keys."
            )

        with open(config_path, 'r') as f:
            return json.load(f)

    def parse_value(self, value: str) -> Tuple[float, str]:
        """
        Parse component value and extract number and unit.
        Examples:
            '100K' -> (100000, 'ohm')
            '10uF' -> (0.00001, 'F')
            '2.2nH' -> (2.2e-9, 'H')
        """
        value = value.strip().upper()

        # Remove parentheses and extra text
        value = re.sub(r'\(.*?\)', '', value).strip()

        # Extract unit suffix
        units = {
            'OHM': ('ohm', 1),
            'K': ('ohm', 1e3),
            'M': ('ohm', 1e6),
            'G': ('ohm', 1e9),
            'F': ('F', 1),
            'UF': ('F', 1e-6),
            'NF': ('F', 1e-9),
            'PF': ('F', 1e-12),
            'H': ('H', 1),
            'UH': ('H', 1e-6),
            'NH': ('H', 1e-9),
            'MH': ('H', 1e-3),
        }

        # Match pattern for value with multiplier
        match = re.match(r'^([\d.]+)(\D*)$', value)
        if not match:
            return (0, '')

        number, suffix = match.groups()

        # Find the matching unit
        for unit_pattern, (unit, multiplier) in units.items():
            if unit_pattern in suffix:
                try:
                    return (float(number) * multiplier, unit)
                except ValueError:
                    return (0, '')

        # Default: treat as ohms if no unit specified
        try:
            return (float(number), 'ohm')
        except ValueError:
            return (0, '')

    def get_footprint_metric(self, footprint: str, case_code: str) -> str:
        """
        Extract metric footprint size from footprint or case code.
        Examples:
            'SMT_0402_1005Metric' -> '0402'
            '0603' -> '0603'
        """
        # Try to extract from footprint string
        metric_patterns = [
            r'0201', r'0402', r'0603', r'0805', r'1206',
            r'1608', r'2012', r'3216', r'3528', r'5025',
            r'6332', r'2512', r'1812', r'1210', r'1005',
        ]

        # Check footprint string
        for pattern in metric_patterns:
            if pattern in footprint:
                return pattern

        # Check case code if provided
        if case_code:
            case_code = case_code.upper()
            # Map case codes to metric sizes
            case_mapping = {
                '0201': '0201',
                '0402': '0402',
                '0603': '0603',
                '0805': '0805',
                '1206': '1206',
                '0306': '0306',
                '0508': '0508',
            }
            for code, metric in case_mapping.items():
                if code in case_code:
                    return metric

        return ''

    def search_digikey(self, value: str, footprint: str, component_type: str) -> Optional[ComponentInfo]:
        """
        Search for components on Digi-Key API
        Returns ComponentInfo if found, None otherwise
        """
        try:
            # Get access token (in production, cache this)
            token_response = requests.post(
                f"{self.digikey_api_base}/v1/oauth2/token",
                headers={
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                data={
                    'client_id': self.config.get('digikey_client_id'),
                    'client_secret': self.config.get('digikey_client_secret'),
                    'grant_type': 'client_credentials'
                }
            )

            if token_response.status_code != 200:
                logger.error(f"Digi-Key token request failed: {token_response.text}")
                return None

            token = token_response.json().get('access_token')

            # Build search parameters
            search_term = f"{value} {footprint}"
            if component_type:
                search_term = f"{component_type} {value} {footprint}"

            # Search for parts
            search_response = requests.get(
                f"{self.digikey_api_base}/Products/v3/Search/Keyword",
                headers={
                    'Authorization': f'Bearer {token}',
                    'X-Digikey-Client-Id': self.config.get('digikey_client_id'),
                    'Content-Type': 'application/json'
                },
                params={
                    'Keyword': search_term,
                    'limit': 10
                }
            )

            if search_response.status_code != 200:
                logger.warning(f"Digi-Key search failed: {search_response.text}")
                return None

            search_data = search_response.json()

            if 'Products' not in search_data or not search_data['Products']:
                return None

            # Find best match by stock and price
            best_part = self._select_best_part(search_data['Products'])

            if best_part:
                return ComponentInfo(
                    manufacturer=best_part.get('Manufacturer', {}).get('Name', ''),
                    part_number=best_part.get('ManufacturerPartNumber', ''),
                    description=best_part.get('DetailedDescription', ''),
                    datasheet=best_part.get('DatasheetUrl', ''),
                    stock_quantity=best_part.get('QuantityAvailable', 0),
                    unit_price=self._extract_price(best_part)
                )

        except Exception as e:
            logger.error(f"Digi-Key search error: {e}")

        return None

    def search_mouser(self, value: str, footprint: str, component_type: str) -> Optional[ComponentInfo]:
        """
        Search for components on Mouser API
        Returns ComponentInfo if found, None otherwise
        """
        try:
            search_term = f"{value} {footprint}"
            if component_type:
                search_term = f"{component_type} {value} {footprint}"

            search_response = requests.post(
                f"{self.mouser_api_base}/product/search",
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f"Bearer {self.config.get('mouser_api_key')}"
                },
                json={
                    'SearchByKeywordRequest': {
                        'keyword': search_term,
                        'records': 10,
                        'searchOptions': 'InStock'
                    }
                }
            )

            if search_response.status_code != 200:
                logger.warning(f"Mouser search failed: {search_response.text}")
                return None

            search_data = search_response.json()

            if 'SearchResults' not in search_data or not search_data['SearchResults']['Parts']:
                return None

            # Find best match by stock and price
            best_part = self._select_best_mouser_part(search_data['SearchResults']['Parts'])

            if best_part:
                return ComponentInfo(
                    manufacturer=best_part.get('Manufacturer', ''),
                    part_number=best_part.get('ManufacturerPartNumber', ''),
                    description=best_part.get('Description', ''),
                    datasheet=best_part.get('DataSheetUrl', ''),
                    stock_quantity=best_part.get('Availability', 0),
                    unit_price=self._extract_mouser_price(best_part)
                )

        except Exception as e:
            logger.error(f"Mouser search error: {e}")

        return None

    def search_jlcpcb(self, value: str, footprint: str, component_type: str,
                      manufacturer: str = "", mfg_part: str = "") -> Optional[ComponentInfo]:
        """
        Search for components on JLCPCB parts database
        Returns ComponentInfo with LCSC part number if found
        """
        try:
            # Build search query
            search_term = value
            if manufacturer:
                search_term = f"{manufacturer} {mfg_part}"

            # JLCPCB doesn't have a public API, so we'll need to use web scraping
            # or use their offline parts database if available
            # For now, this is a placeholder for the actual implementation

            # Search priority: match by manufacturer part number first, then by value/footprint
            if mfg_part:
                # Try to find exact match by manufacturer part number
                pass

            # Search by value and footprint
            pass

            # Note: Implementing JLCPCB search requires:
            # 1. Either web scraping (may violate ToS)
            # 2. Using their official API (requires partnership)
            # 3. Downloading and using their offline parts database

            logger.info(f"JLCPCB search for {value} {footprint} - requires implementation")
            return None

        except Exception as e:
            logger.error(f"JLCPCB search error: {e}")

        return None

    def _select_best_part(self, products: List[dict]) -> Optional[dict]:
        """
        Select the best part from search results based on stock and price
        """
        # Filter to parts with stock
        in_stock = [p for p in products if p.get('QuantityAvailable', 0) > 0]

        if not in_stock:
            # If no in-stock parts, return the first available
            return products[0] if products else None

        # Sort by quantity (descending), then by price (ascending)
        def sort_key(part):
            stock = part.get('QuantityAvailable', 0)
            price = self._extract_price(part)
            return (-stock, price)

        in_stock.sort(key=sort_key)
        return in_stock[0]

    def _select_best_mouser_part(self, parts: List[dict]) -> Optional[dict]:
        """Select best part from Mouser search results"""
        # Mouser availability format varies - handle common formats
        in_stock = []
        for part in parts:
            availability = part.get('Availability', '0')
            # Extract number from string like "In Stock: 5,000"
            match = re.search(r'(\d+)', str(availability))
            if match:
                stock = int(match.group(1))
                if stock > 0:
                    part['_stock'] = stock
                    in_stock.append(part)

        if not in_stock:
            return parts[0] if parts else None

        # Sort by quantity (descending), then by price (ascending)
        def sort_key(part):
            stock = part.get('_stock', 0)
            price = self._extract_mouser_price(part)
            return (-stock, price)

        in_stock.sort(key=sort_key)
        return in_stock[0]

    def _extract_price(self, part: dict) -> float:
        """Extract unit price from Digi-Key part data"""
        try:
            pricing = part.get('StandardPricing', [])
            if pricing:
                # Get price for single unit or smallest quantity
                pricing.sort(key=lambda x: x.get('BreakQuantity', 1))
                return float(pricing[0].get('UnitPrice', 0.0))
        except (ValueError, KeyError):
            pass
        return float('inf')

    def _extract_mouser_price(self, part: dict) -> float:
        """Extract unit price from Mouser part data"""
        try:
            price_breaks = part.get('PriceBreaks', [])
            if price_breaks:
                # Get price for single unit or smallest quantity
                price_breaks.sort(key=lambda x: int(x.get('Quantity', 1)))
                return float(price_breaks[0].get('Price', 0.0).replace(',', ''))
        except (ValueError, KeyError):
            pass
        return float('inf')

    def determine_component_type(self, reference: str, value: str, description: str) -> str:
        """
        Determine component type based on reference designator and value
        """
        ref = reference.upper().split(',')[0]

        if ref.startswith('R'):
            return 'resistor'
        elif ref.startswith('C'):
            return 'capacitor'
        elif ref.startswith('L'):
            return 'inductor'
        elif ref.startswith('D') or ref.startswith('LED'):
            return 'diode'
        elif ref.startswith('Q'):
            return 'transistor'
        elif ref.startswith('U') or ref.startswith('IC'):
            return 'ic'
        elif ref.startswith('J') or ref.startswith('P'):
            return 'connector'
        elif ref.startswith('X') or ref.startswith('Y'):
            return 'oscillator'
        elif ref.startswith('S') or ref.startswith('SW'):
            return 'switch'
        elif ref.startswith('TP'):
            return 'testpoint'
        else:
            return ''

    def source_component(self, row: Dict[str, str]) -> Optional[ComponentInfo]:
        """
        Source a component from suppliers
        Returns ComponentInfo if found, None otherwise
        """
        reference = row.get('Reference', '')
        value = row.get('Value', '').strip()
        footprint = row.get('Footprint', '')
        case_code = row.get('CASE CODE (METRIC)', '')
        existing_mfg = row.get('Manufacturer_Name', '')
        existing_part = row.get('Manufacturer_Part_Number', '')

        # Skip if already populated
        if existing_mfg and existing_part and existing_mfg.strip():
            logger.info(f"Skipping {reference} - already has manufacturer info")
            self.parts_found += 1
            return None

        # Skip excluded components
        exclude = row.get('Exclude from BOM', '')
        if exclude and exclude.strip():
            logger.info(f"Skipping {reference} - excluded from BOM")
            return None

        # Determine component type
        component_type = self.determine_component_type(reference, value, '')

        # Get metric footprint
        metric_footprint = self.get_footprint_metric(footprint, case_code)

        logger.info(f"Sourcing {reference}: {value}, footprint: {metric_footprint}")

        # Try Digi-Key first
        logger.info("  Searching Digi-Key...")
        component_info = self.search_digikey(value, metric_footprint, component_type)

        # If not found, try Mouser
        if not component_info:
            logger.info("  Searching Mouser...")
            component_info = self.search_mouser(value, metric_footprint, component_type)

        # If found on either supplier, try to find JLCPCB equivalent
        if component_info:
            logger.info("  Searching JLCPCB equivalent...")
            jlcpcb_info = self.search_jlcpcb(
                value,
                metric_footprint,
                component_type,
                component_info.manufacturer,
                component_info.part_number
            )
            if jlcpcb_info and jlcpcb_info.lcsc_part:
                component_info.lcsc_part = jlcpcb_info.lcsc_part
                logger.info(f"  Found JLCPCB LCSC part: {jlcpcb_info.lcsc_part}")

            self.parts_found += 1
            return component_info
        else:
            self.parts_not_found += 1
            logger.warning(f"  No matching component found for {reference}")
            return None

    def process_bom(self, input_file: str) -> str:
        """
        Process a BOM file and return the output file path
        """
        input_path = Path(input_file)
        output_path = input_path.parent / f"{input_path.stem}_sourced{input_path.suffix}"

        logger.info(f"Processing BOM file: {input_path}")
        logger.info(f"Output will be: {output_path}")

        # Read input BOM
        with open(input_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            fieldnames = reader.fieldnames

        # Process each component
        for i, row in enumerate(rows, 1):
            logger.info(f"\n[{i}/{len(rows)}] Processing component...")
            component_info = self.source_component(row)

            if component_info:
                # Update the row with found information
                row['Manufacturer_Name'] = component_info.manufacturer
                row['Manufacturer_Part_Number'] = component_info.part_number
                row['Description'] = component_info.description
                row['Datasheet'] = component_info.datasheet
                if component_info.lcsc_part:
                    row['LCSC Part #'] = component_info.lcsc_part
                    row['JLCPCB Part #'] = component_info.lcsc_part

        # Write output BOM
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        logger.info(f"\n" + "="*60)
        logger.info("BOM sourcing complete!")
        logger.info(f"Parts found: {self.parts_found}")
        logger.info(f"Parts not found: {self.parts_not_found}")
        logger.info(f"Output file: {output_path}")
        logger.info("="*60)

        return str(output_path)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description='BOM Sourcing Utility - Automatically source components from suppliers'
    )
    parser.add_argument(
        'bom_file',
        help='Path to the input BOM CSV file'
    )
    parser.add_argument(
        '--config',
        default='config.json',
        help='Path to the configuration file (default: config.json)'
    )

    args = parser.parse_args()

    try:
        utility = BOMSourcingUtility(args.config)
        output_file = utility.process_bom(args.bom_file)
        print(f"\nSuccess! Output file: {output_file}")
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
