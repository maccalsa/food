"""Async script to extract COFID data from Excel and populate database."""

import asyncio
import logging
from decimal import Decimal
from pathlib import Path
from typing import Any

import aiofiles
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.database import AsyncSessionLocal, Base, engine, init_db
from app.models.food import Food
from app.models.nutrient import Nutrient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Common nutrient column mappings (normalized names)
NUTRIENT_MAPPINGS: dict[str, str] = {
    "energy_kcal": "energy_kcal",
    "energy_kj": "energy_kj",
    "protein": "protein_g",
    "fat": "fat_g",
    "saturated_fat": "saturated_fat_g",
    "carbohydrate": "carbohydrate_g",
    "sugars": "sugars_g",
    "fibre": "fibre_g",
    "salt": "salt_g",
    "sodium": "sodium_mg",
}

# Standard nutrient units
NUTRIENT_UNITS: dict[str, str] = {
    "energy_kcal": "kcal",
    "energy_kj": "kj",
    "protein_g": "g",
    "fat_g": "g",
    "saturated_fat_g": "g",
    "carbohydrate_g": "g",
    "sugars_g": "g",
    "fibre_g": "g",
    "salt_g": "g",
    "sodium_mg": "mg",
}


def normalize_column_name(col_name: str) -> str:
    """
    Normalize column names from Excel to standard format.

    Args:
        col_name: Original column name

    Returns:
        Normalized column name
    """
    col_lower = col_name.lower().strip()
    # Remove common prefixes/suffixes
    col_lower = col_lower.replace("(g)", "").replace("(mg)", "").replace("(kcal)", "")
    col_lower = col_lower.replace("per 100g", "").replace("per 100 g", "")
    col_lower = col_lower.strip().replace(" ", "_")

    # Map to standard names
    for key, value in NUTRIENT_MAPPINGS.items():
        if key in col_lower or col_lower in key:
            return value

    return col_lower


def extract_nutrients_from_row(row: pd.Series, food_id: int) -> list[Nutrient]:
    """
    Extract nutrient data from a DataFrame row.

    Args:
        row: DataFrame row containing nutrient data
        food_id: ID of the food item

    Returns:
        List of Nutrient objects
    """
    nutrients: list[Nutrient] = []

    # Skip non-nutrient columns
    skip_columns = {
        "name", "food_name", "food code", "food_code",
        "category", "description", "id", "group", "previous",
        "main data references", "main_data_references", "footnote",
        "description group", "description_group",
    }

    for col_name, value in row.items():
        if col_name.lower() in skip_columns:
            continue

        if pd.isna(value) or value == "":
            continue

        try:
            nutrient_name = normalize_column_name(str(col_name))
            numeric_value = float(value)

            # Determine unit
            unit = "g"  # default
            if "mg" in str(col_name).lower():
                unit = "mg"
            elif "kcal" in str(col_name).lower():
                unit = "kcal"
            elif "kj" in str(col_name).lower():
                unit = "kj"
            elif nutrient_name in NUTRIENT_UNITS:
                unit = NUTRIENT_UNITS[nutrient_name]

            nutrient = Nutrient(
                food_id=food_id,
                nutrient_name=nutrient_name,
                value_per_100g=Decimal(str(numeric_value)),
                unit=unit,
            )
            nutrients.append(nutrient)
        except (ValueError, TypeError) as e:
            logger.warning(f"Could not parse nutrient {col_name}: {e}")
            continue

    return nutrients


def is_valid_food_row(row: pd.Series, name_column: str, code_column: str | None) -> bool:
    """
    Check if a row contains valid food data.

    Args:
        row: DataFrame row
        name_column: Name of the food name column
        code_column: Name of the food code column (optional)

    Returns:
        True if row contains valid food data
    """
    food_name = str(row.get(name_column, "")).strip()

    # Skip empty or invalid names
    if not food_name or food_name.lower() in ("nan", "none", ""):
        return False

    # Skip header rows and metadata
    if food_name.upper() in (
        "WATER", "TOTNIT", "PROT", "FAT", "CHO", "KCALS", "KJ",
        "FOOD CODE", "FOOD NAME", "DESCRIPTION", "GROUP",
        "TOTAL NITROGEN", "PROTEIN", "CARBOHYDRATE", "ENERGY",
    ):
        return False

    # Skip rows that look like notes/metadata
    if any(indicator in food_name for indicator in [
        "·", "update", "report", "incorporates", "corrected",
        "values remain", "unchanged", "note", "footnote",
    ]):
        return False

    # If code column exists, check it's not empty
    if code_column:
        food_code = str(row.get(code_column, "")).strip()
        if not food_code or food_code.lower() == "nan":
            return False

    return True


async def process_excel_sheet(
    session: AsyncSession,
    file_path: Path,
    sheet_name: str,
    batch_size: int = 100,
) -> int:
    """
    Process a single Excel sheet and insert data into database.

    Args:
        session: Database session
        file_path: Path to Excel file
        sheet_name: Name of the sheet to process
        batch_size: Number of rows to process in each batch

    Returns:
        Number of foods inserted
    """
    logger.info(f"Processing sheet: {sheet_name}")

    # Read Excel sheet (skip first 2 rows which are headers)
    df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)

    if df.empty:
        logger.warning(f"Sheet {sheet_name} is empty")
        return 0

    # Find the actual header row (usually row 1, which becomes index 1)
    # Look for row containing "Food Name" or "Food Code"
    header_row_idx = None
    for idx in range(min(5, len(df))):
        row_values = [str(val).lower() for val in df.iloc[idx].values if pd.notna(val)]
        if any("food name" in str(val).lower() or "food code" in str(val).lower() for val in df.iloc[idx].values if pd.notna(val)):
            header_row_idx = idx
            break

    if header_row_idx is None:
        logger.warning(f"Could not find header row in sheet {sheet_name}")
        return 0

    # Re-read with proper header
    df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row_idx)

    # Skip the description row (usually row after header)
    if len(df) > 0:
        first_row_name = str(df.iloc[0].get("Food Name", "")).strip().upper()
        if first_row_name in ("WATER", "TOTNIT", "PROT", "FAT"):
            df = df.iloc[1:].reset_index(drop=True)

    if df.empty:
        logger.warning(f"Sheet {sheet_name} has no data rows")
        return 0

    # Identify columns
    name_column = None
    code_column = None

    for col in df.columns:
        col_lower = str(col).lower()
        if "food name" in col_lower or (name_column is None and "name" in col_lower):
            name_column = col
        if "food code" in col_lower or (code_column is None and "code" in col_lower):
            code_column = col

    if name_column is None:
        logger.warning(f"Could not find food name column in sheet {sheet_name}")
        return 0

    foods_inserted = 0
    total_rows = len(df)

    # Process in batches
    for start_idx in range(0, total_rows, batch_size):
        end_idx = min(start_idx + batch_size, total_rows)
        batch_df = df.iloc[start_idx:end_idx]

        # First pass: collect valid rows with their data
        valid_rows: list[tuple[pd.Series, str]] = []
        for _, row in batch_df.iterrows():
            # Validate row
            if not is_valid_food_row(row, name_column, code_column):
                continue

            food_name = str(row[name_column]).strip()

            # Check if food already exists (handle duplicates gracefully)
            result = await session.execute(
                select(Food).where(Food.name == food_name)
            )
            existing_food = result.scalars().first()

            if existing_food:
                logger.debug(f"Food '{food_name}' already exists, skipping")
                continue

            # Check if row has nutrients before adding
            # Create a temporary food to extract nutrients
            temp_food_id = 999999  # Temporary ID for nutrient extraction
            nutrients = extract_nutrients_from_row(row, temp_food_id)
            if nutrients:  # Only process rows with nutrients
                valid_rows.append((row, food_name))

        # Second pass: create foods and nutrients
        foods_to_insert: list[Food] = []
        nutrients_to_insert: list[Nutrient] = []

        for row, food_name in valid_rows:
            # Create food
            food = Food(
                name=food_name,
                category=sheet_name,  # Use sheet name as category
                description=None,
            )
            foods_to_insert.append(food)

        # Bulk insert foods
        if foods_to_insert:
            session.add_all(foods_to_insert)
            await session.flush()  # Get IDs

            # Extract nutrients for each food
            for idx, (row, _) in enumerate(valid_rows):
                if idx < len(foods_to_insert):
                    food = foods_to_insert[idx]
                    if food.id:
                        nutrients = extract_nutrients_from_row(row, food.id)
                        nutrients_to_insert.extend(nutrients)

            # Bulk insert nutrients
            if nutrients_to_insert:
                session.add_all(nutrients_to_insert)

            await session.commit()
            foods_inserted += len(foods_to_insert)
            logger.info(
                f"Inserted {len(foods_to_insert)} foods with "
                f"{len(nutrients_to_insert)} nutrients from batch "
                f"{start_idx}-{end_idx}"
            )

    return foods_inserted


async def extract_cofid_data(
    excel_path: str | Path,
    sheet_names: list[str] | None = None,
) -> None:
    """
    Extract COFID data from Excel file and populate database.

    Args:
        excel_path: Path to COFID Excel file
        sheet_names: Optional list of sheet names to process. If None, processes all sheets.
    """
    excel_path = Path(excel_path)

    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    logger.info(f"Starting data extraction from {excel_path}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Read Excel file to get sheet names
    excel_file = pd.ExcelFile(excel_path)
    available_sheets = excel_file.sheet_names

    # Filter out metadata sheets
    metadata_keywords = [
        "list of tables",
        "notes",
        "factors",
        "table of contents",
        "contents",
    ]

    if sheet_names is None:
        # Filter out metadata sheets
        sheet_names = [
            s for s in available_sheets
            if not any(keyword in s.lower() for keyword in metadata_keywords)
        ]
    else:
        # Filter to only existing sheets and exclude metadata
        sheet_names = [
            s for s in sheet_names
            if s in available_sheets
            and not any(keyword in s.lower() for keyword in metadata_keywords)
        ]

    logger.info(f"Found {len(available_sheets)} total sheets. Processing {len(sheet_names)} data sheets.")

    total_foods = 0

    async with AsyncSessionLocal() as session:
        for sheet_name in sheet_names:
            try:
                foods_count = await process_excel_sheet(
                    session,
                    excel_path,
                    sheet_name,
                )
                total_foods += foods_count
            except Exception as e:
                logger.error(f"Error processing sheet {sheet_name}: {e}", exc_info=True)
                await session.rollback()
                continue

    logger.info(f"Data extraction complete. Total foods inserted: {total_foods}")


async def main() -> None:
    """Main entry point."""
    # Get Excel file path
    excel_file = Path(__file__).parent.parent / "McCance_Widdowsons_Composition_of_Foods_Integrated_Dataset_2021..xlsx"

    if not excel_file.exists():
        logger.error(f"Excel file not found at {excel_file}")
        logger.info("Please ensure the COFID Excel file is in the project root directory")
        return

    try:
        await extract_cofid_data(excel_file)
    except Exception as e:
        logger.error(f"Data extraction failed: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())

