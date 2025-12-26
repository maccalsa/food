"""Async script to extract COFID data from Excel and populate database."""

import argparse
import asyncio
import logging
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

# Add project root to Python path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Check if running in Poetry environment or provide helpful error
try:
    import pydantic_settings  # noqa: F401
except ImportError:
    print(
        "Error: Dependencies not found. Please run this script using Poetry:\n"
        "  poetry run python scripts/extract_cofid_data.py --parse-only\n"
        "Or use the Makefile:\n"
        "  make parse-only\n"
        "\n"
        "If you haven't installed dependencies yet, run:\n"
        "  poetry install\n",
        file=sys.stderr,
    )
    sys.exit(1)

# Now safe to import app modules
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import AsyncSessionLocal, init_db
from app.models.food import Food
from app.models.nutrient import Nutrient
from app.utils.cofid_parser import CoFIDParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def _derive_category_from_group(group: str | None) -> str | None:
    """
    Derive food category from group code.

    Based on Appendix B of CoFID documentation.

    Args:
        group: Group code (e.g., "AA", "BA", "DG")

    Returns:
        Category name or None
    """
    if not group:
        return None

    # Map first letter to main category
    first_letter = group[0].upper()
    category_map = {
        "A": "Cereals and cereal products",
        "B": "Milk and milk products",
        "C": "Eggs",
        "D": "Vegetables",
        "F": "Fruit",
        "G": "Nuts and seeds",
        "H": "Herbs and spices",
        "J": "Fish and fish products",
        "M": "Meat and meat products",
        "O": "Fats and oils",
        "P": "Beverages",
        "Q": "Alcoholic beverages",
        "S": "Sugars, preserves and snacks",
        "W": "Soups, sauces and miscellaneous foods",
    }

    return category_map.get(first_letter)


async def insert_parsed_food(
    session: AsyncSession,
    parsed_food_data: dict[int, Any],  # ParsedFood from cofid_parser
    batch_size: int = 100,
) -> tuple[int, int]:
    """
    Insert parsed food data into database.

    Args:
        session: Database session
        parsed_food_data: Dictionary of parsed food data from CoFIDParser
        batch_size: Number of foods to process per batch

    Returns:
        Tuple of (foods_inserted, nutrients_inserted)
    """
    foods_inserted = 0
    nutrients_inserted = 0

    food_codes = list(parsed_food_data.keys())
    total_foods = len(food_codes)

    logger.info(f"Inserting {total_foods} foods into database")

    # Process in batches
    for batch_start in range(0, total_foods, batch_size):
        batch_end = min(batch_start + batch_size, total_foods)
        batch_codes = food_codes[batch_start:batch_end]

        foods_to_insert: list[Food] = []
        nutrients_to_insert: list[Nutrient] = []

        for food_code in batch_codes:
            parsed_food = parsed_food_data[food_code]
            metadata = parsed_food.metadata

            # Check if food already exists (by food_code)
            result = await session.execute(
                select(Food).where(Food.food_code == food_code)
            )
            existing_food = result.scalars().first()

            if existing_food:
                logger.debug(f"Food with code {food_code} already exists, skipping")
                continue

            # Create Food object
            food = Food(
                food_code=metadata.food_code,
                name=metadata.name,
                group=metadata.group,
                category=_derive_category_from_group(metadata.group),
                description=metadata.description,
                previous_codes=metadata.previous_codes,
                main_data_reference=metadata.main_data_reference,
            )
            foods_to_insert.append(food)

        # Bulk insert foods
        if foods_to_insert:
            session.add_all(foods_to_insert)
            await session.flush()  # Get IDs

            # Create nutrients for each food
            for food in foods_to_insert:
                food_code = food.food_code
                parsed_food = parsed_food_data[food_code]
                nutrients_dict = parsed_food.nutrients

                for nutrient_data in nutrients_dict.values():
                    # Skip if no value and not special
                    if (
                        nutrient_data.value is None
                        and not nutrient_data.is_trace
                        and not nutrient_data.is_not_determined
                    ):
                        continue

                    nutrient = Nutrient(
                        food_id=food.id,
                        nutrient_name=nutrient_data.name,
                        nutrient_acronym=nutrient_data.acronym,
                        value_per_100g=(
                            Decimal(str(nutrient_data.value))
                            if nutrient_data.value is not None
                            else None
                        ),
                        unit=nutrient_data.unit,
                        is_trace=nutrient_data.is_trace,
                        is_not_determined=nutrient_data.is_not_determined,
                    )
                    nutrients_to_insert.append(nutrient)
                    nutrients_to_insert.append(nutrient)

            # Bulk insert nutrients
            if nutrients_to_insert:
                session.add_all(nutrients_to_insert)

            await session.commit()

            foods_inserted += len(foods_to_insert)
            nutrients_inserted += len(nutrients_to_insert)

            logger.info(
                f"Inserted batch {batch_start}-{batch_end}: "
                f"{len(foods_to_insert)} foods, {len(nutrients_to_insert)} nutrients"
            )

    return foods_inserted, nutrients_inserted


async def parse_excel_to_json(
    excel_path: str | Path,
    output_json_path: str | Path,
    metadata_sheet: str = "Proximates",
) -> None:
    """
    Parse Excel file and save to JSON intermediary format (without database insertion).

    This separates parsing from database insertion, allowing you to:
    - Inspect parsed data before insertion
    - Re-run insertion without re-parsing Excel
    - Test insertion logic independently

    Args:
        excel_path: Path to COFID Excel file
        output_json_path: Path to save JSON file
        metadata_sheet: Sheet name to extract metadata from (default: "Proximates")
    """
    excel_path = Path(excel_path)
    output_json_path = Path(output_json_path)

    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    logger.info(f"Parsing Excel file: {excel_path}")

    # Parse Excel file
    parser = CoFIDParser(excel_path)
    parsed_foods = parser.parse(metadata_sheet=metadata_sheet)

    if not parsed_foods:
        logger.warning("No foods parsed from Excel file")
        return

    logger.info(f"Parsed {len(parsed_foods)} foods from Excel")

    # Save to JSON
    parser.save_to_json(parsed_foods, output_json_path)
    logger.info(f"Saved intermediary format to {output_json_path}")


async def load_json_to_database(
    json_path: str | Path,
    batch_size: int = 100,
) -> None:
    """
    Load parsed food data from JSON and insert into database.

    This allows inserting data without re-parsing the Excel file.

    Args:
        json_path: Path to JSON file (intermediary format)
        batch_size: Number of foods to process per batch
    """
    json_path = Path(json_path)

    if not json_path.exists():
        raise FileNotFoundError(f"JSON file not found: {json_path}")

    logger.info(f"Loading parsed data from {json_path}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Load from JSON
    parsed_foods = CoFIDParser.load_from_json(json_path)

    if not parsed_foods:
        logger.warning("No foods loaded from JSON file")
        return

    logger.info(f"Loaded {len(parsed_foods)} foods from JSON")

    # Insert into database
    async with AsyncSessionLocal() as session:
        try:
            foods_count, nutrients_count = await insert_parsed_food(
                session, parsed_foods, batch_size=batch_size
            )
            logger.info(
                f"Data insertion complete. "
                f"Inserted {foods_count} foods with {nutrients_count} nutrients"
            )
        except Exception as e:
            logger.error(f"Error during database insertion: {e}", exc_info=True)
            await session.rollback()
            raise


async def extract_cofid_data(
    excel_path: str | Path,
    metadata_sheet: str = "Proximates",
    batch_size: int = 100,
    save_intermediary: bool = False,
    intermediary_path: str | Path | None = None,
) -> None:
    """
    Extract COFID data from Excel file and populate database.

    This function combines parsing and insertion. For separation, use:
    - parse_excel_to_json() to parse and save intermediary format
    - load_json_to_database() to load and insert from JSON

    Args:
        excel_path: Path to COFID Excel file
        metadata_sheet: Sheet name to extract metadata from (default: "Proximates")
        batch_size: Number of foods to process per batch
        save_intermediary: If True, save parsed data to JSON before inserting
        intermediary_path: Path to save intermediary JSON (if save_intermediary=True)
    """
    excel_path = Path(excel_path)

    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    logger.info(f"Starting data extraction from {excel_path}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Parse Excel file
    logger.info("Parsing Excel file...")
    parser = CoFIDParser(excel_path)
    parsed_foods = parser.parse(metadata_sheet=metadata_sheet)

    if not parsed_foods:
        logger.warning("No foods parsed from Excel file")
        return

    logger.info(f"Parsed {len(parsed_foods)} foods from Excel")

    # Optionally save intermediary format
    if save_intermediary:
        if intermediary_path is None:
            intermediary_path = excel_path.with_suffix(".json")
        parser.save_to_json(parsed_foods, intermediary_path)
        logger.info(f"Saved intermediary format to {intermediary_path}")

    # Insert into database
    async with AsyncSessionLocal() as session:
        try:
            foods_count, nutrients_count = await insert_parsed_food(
                session, parsed_foods, batch_size=batch_size
            )
            logger.info(
                f"Data extraction complete. "
                f"Inserted {foods_count} foods with {nutrients_count} nutrients"
            )
        except Exception as e:
            logger.error(f"Error during database insertion: {e}", exc_info=True)
            await session.rollback()
            raise


async def main() -> None:
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description="Extract COFID data from Excel and populate database or save intermediary format"
    )
    parser.add_argument(
        "--excel",
        type=str,
        default=None,
        help="Path to Excel file (default: auto-detect in project root)",
    )
    parser.add_argument(
        "--parse-only",
        action="store_true",
        help="Only parse Excel and save to JSON, do not insert into database",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output path for JSON file (used with --parse-only)",
    )
    parser.add_argument(
        "--load-json",
        type=str,
        default=None,
        help="Load from JSON file and insert into database (instead of parsing Excel)",
    )
    parser.add_argument(
        "--metadata-sheet",
        type=str,
        default="Proximates",
        help="Sheet name to extract metadata from (default: Proximates)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of foods to process per batch (default: 100)",
    )

    args = parser.parse_args()

    # Handle load-json mode
    if args.load_json:
        json_path = Path(args.load_json)
        if not json_path.exists():
            logger.error(f"JSON file not found: {json_path}")
            return
        try:
            await load_json_to_database(json_path, batch_size=args.batch_size)
        except Exception as e:
            logger.error(f"Failed to load JSON and insert: {e}", exc_info=True)
            raise
        return

    # Get Excel file path
    if args.excel:
        excel_file = Path(args.excel)
    else:
        excel_file = (
            Path(__file__).parent.parent
            / "McCance_Widdowsons_Composition_of_Foods_Integrated_Dataset_2021..xlsx"
        )

    if not excel_file.exists():
        logger.error(f"Excel file not found at {excel_file}")
        logger.info("Please ensure the COFID Excel file exists or provide --excel path")
        return

    # Handle parse-only mode
    if args.parse_only:
        output_path = Path(args.output) if args.output else excel_file.with_suffix(".json")
        try:
            await parse_excel_to_json(
                excel_file,
                output_path,
                metadata_sheet=args.metadata_sheet,
            )
        except Exception as e:
            logger.error(f"Failed to parse Excel: {e}", exc_info=True)
            raise
        return

    # Default: parse and insert
    try:
        await extract_cofid_data(
            excel_file,
            metadata_sheet=args.metadata_sheet,
            batch_size=args.batch_size,
        )
    except Exception as e:
        logger.error(f"Data extraction failed: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())
