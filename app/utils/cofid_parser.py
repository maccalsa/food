"""Parser for CoFID Excel data into structured Python objects."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from app.utils.nutrient_mapping import (
    get_nutrient_mapping,
    get_nutrient_name,
    get_nutrient_unit,
    parse_nutrient_value,
)

logger = logging.getLogger(__name__)


@dataclass
class NutrientData:
    """Represents a single nutrient value for a food."""

    acronym: str
    name: str
    unit: str
    value: float | None = None
    is_trace: bool = False
    is_not_determined: bool = False

    def __post_init__(self) -> None:
        """Normalize name and unit if not provided."""
        if not self.name:
            self.name = get_nutrient_name(self.acronym)
        if not self.unit:
            self.unit = get_nutrient_unit(self.acronym)


@dataclass
class FoodMetadata:
    """Metadata for a food item from CoFID."""

    food_code: int
    name: str
    group: str | None = None
    description: str | None = None
    previous_codes: str | None = None
    main_data_reference: str | None = None


@dataclass
class ParsedFood:
    """Complete parsed food data with metadata and nutrients."""

    metadata: FoodMetadata
    nutrients: dict[str, NutrientData] = field(default_factory=dict)

    def add_nutrient(self, nutrient: NutrientData) -> None:
        """Add a nutrient to this food."""
        self.nutrients[nutrient.acronym] = nutrient


class CoFIDParser:
    """Parser for CoFID Excel files."""

    # Metadata sheets to skip
    METADATA_SHEETS = {
        "factors",  # Contains conversion factors, not food data
        "list of tables",
        "notes",
        "table of contents",
        "contents",
    }

    # Columns that contain food metadata (not nutrients)
    METADATA_COLUMNS = {
        "NUMB",  # Food code
        "NAME",  # Food name
        "DESC",  # Description
        "GROUP",  # Group code
        "PREV",  # Previous codes
        "COMM",  # Comments/main data reference
        "COMMENTS",  # Alternative name for comments
    }

    def __init__(self, excel_path: Path | str) -> None:
        """
        Initialize parser with Excel file path.

        Args:
            excel_path: Path to CoFID Excel file
        """
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {self.excel_path}")

        self._excel_file: pd.ExcelFile | None = None
        self._sheet_names: list[str] = []

    def _load_excel(self) -> None:
        """Load Excel file and get sheet names."""
        if self._excel_file is None:
            self._excel_file = pd.ExcelFile(self.excel_path)
            # Filter out metadata sheets (case-insensitive, partial match)
            self._sheet_names = []
            all_sheets = self._excel_file.sheet_names
            logger.debug(f"Found {len(all_sheets)} total sheets in Excel file")
            
            for name in all_sheets:
                name_lower = name.lower().strip()
                # Skip if it's a metadata sheet or contains "notes" or "contents"
                # Note: "Factors" sheet contains conversion factors, not food data, so skip it
                is_metadata = (
                    name_lower in self.METADATA_SHEETS
                    or "notes" in name_lower
                    or "contents" in name_lower
                    or name_lower.startswith("list")
                    or "factors" in name_lower  # Factors sheet doesn't contain food metadata
                )
                if not is_metadata:
                    self._sheet_names.append(name)
                else:
                    logger.debug(f"Skipping metadata sheet: {name}")
            
            logger.info(f"Filtered to {len(self._sheet_names)} data sheets: {self._sheet_names[:5]}...")

    def _find_header_row(self, df: pd.DataFrame, max_rows: int = 10) -> int | None:
        """
        Find the header row in a DataFrame.

        Headers are typically in rows 1-3. Look for row containing "NUMB" or "NAME".

        Args:
            df: DataFrame to search
            max_rows: Maximum number of rows to check

        Returns:
            Index of header row, or None if not found
        """
        for idx in range(min(max_rows, len(df))):
            row_values = [str(val).upper().strip() for val in df.iloc[idx].values if pd.notna(val)]
            # Check for common header patterns
            if any(
                keyword in val
                for val in row_values
                for keyword in ["NUMB", "NAME", "FOOD CODE", "FOOD NAME", "DESC", "GROUP"]
            ):
                logger.debug(f"Found header row at index {idx}: {row_values[:5]}")
                return idx
        logger.warning(f"Could not find header row in first {max_rows} rows")
        return None

    def _normalize_column_name(self, col_name: str) -> str:
        """
        Normalize column name to CoFID acronym.

        Args:
            col_name: Original column name

        Returns:
            Normalized acronym
        """
        # Remove common prefixes/suffixes and normalize
        normalized = str(col_name).upper().strip()
        normalized = normalized.replace("(G)", "").replace("(MG)", "").replace("(KCAL)", "")
        normalized = normalized.replace("PER 100G", "").replace("PER 100 G", "")
        normalized = normalized.strip()
        return normalized

    def _extract_food_metadata(self, sheet_name: str = "Proximates") -> dict[int, FoodMetadata]:
        """
        Extract food metadata from a primary sheet (usually Proximates).

        Args:
            sheet_name: Name of sheet to extract metadata from (can be partial match)

        Returns:
            Dictionary mapping food_code to FoodMetadata
        """
        self._load_excel()

        # Try exact match first
        if sheet_name not in self._sheet_names:
            # Try case-insensitive partial match (handles "1.3 Proximates" vs "Proximates")
            sheet_name_lower = sheet_name.lower()
            matched_sheet = None
            
            # First, try to find a sheet that ends with or contains the desired name
            for candidate in self._sheet_names:
                candidate_lower = candidate.lower()
                # Check if sheet name ends with desired name (handles "1.3 Proximates")
                if candidate_lower.endswith(sheet_name_lower) or sheet_name_lower in candidate_lower:
                    # Prefer exact end match over contains
                    if candidate_lower.endswith(sheet_name_lower):
                        matched_sheet = candidate
                        break
                    elif matched_sheet is None:
                        matched_sheet = candidate
            
            if matched_sheet:
                logger.info(f"Found sheet '{matched_sheet}' matching '{sheet_name}'")
                sheet_name = matched_sheet
            else:
                # Fallback: find first non-metadata, non-factors sheet
                logger.warning(f"Sheet matching '{sheet_name}' not found, trying first available data sheet")
                if not self._sheet_names:
                    raise ValueError("No data sheets found in Excel file")
                
                # Prioritize Proximates, then other nutrient sheets, avoid Factors
                priority_order = ["proximates", "inorganics", "vitamins"]
                matched_sheet = None
                
                for priority in priority_order:
                    for candidate in self._sheet_names:
                        if priority in candidate.lower() and "factors" not in candidate.lower():
                            matched_sheet = candidate
                            break
                    if matched_sheet:
                        break
                
                # If no priority match, find any non-factors sheet
                if not matched_sheet:
                    for candidate in self._sheet_names:
                        candidate_lower = candidate.lower()
                        if (
                            "factors" not in candidate_lower
                            and "notes" not in candidate_lower
                            and "contents" not in candidate_lower
                        ):
                            matched_sheet = candidate
                            break
                
                if matched_sheet:
                    logger.info(f"Using sheet '{matched_sheet}' for metadata extraction")
                    sheet_name = matched_sheet
                else:
                    raise ValueError(
                        f"Could not find a suitable data sheet. Available sheets: {self._sheet_names}"
                    )

        # Read sheet without header first to find header row
        df_raw = pd.read_excel(self.excel_path, sheet_name=sheet_name, header=None)
        header_row = self._find_header_row(df_raw)

        if header_row is None:
            # Log first few rows for debugging
            logger.warning(f"Could not find header row. First 3 rows:")
            for i in range(min(3, len(df_raw))):
                logger.warning(f"  Row {i}: {list(df_raw.iloc[i].values[:5])}")
            raise ValueError(f"Could not find header row in sheet '{sheet_name}'")

        # Read with proper header - keep original column names for now
        df = pd.read_excel(self.excel_path, sheet_name=sheet_name, header=header_row)
        
        # CoFID format: Headers are in rows 1-3, data starts after that
        # Check if first row after header is empty or contains header-like data
        rows_skipped_at_start = 0
        while len(df) > 0:
            first_row = df.iloc[0]
            # Check if first row looks like a header row (contains "WATER", "TOTNIT", etc.)
            first_row_values = [str(val).upper().strip() for val in first_row.values[:10] if pd.notna(val)]
            # Also check if code/name columns are empty or contain header text
            code_val = str(first_row.get(df.columns[0] if len(df.columns) > 0 else None, "")).upper().strip() if len(df.columns) > 0 else ""
            name_val = str(first_row.get(df.columns[1] if len(df.columns) > 1 else None, "")).upper().strip() if len(df.columns) > 1 else ""
            
            is_header_like = (
                any(keyword in val for val in first_row_values for keyword in ["WATER", "TOTNIT", "PROT", "FAT", "CHO"])
                or code_val in ["WATER", "TOTNIT", "PROT", "FAT", "NUMB", "FOOD CODE"]
                or name_val in ["WATER", "TOTNIT", "PROT", "FAT", "NAME", "FOOD NAME"]
                or (pd.isna(first_row.iloc[0]) and pd.isna(first_row.iloc[1]) if len(first_row) >= 2 else False)
            )
            
            if is_header_like:
                logger.debug(f"Skipping row {rows_skipped_at_start} - looks like header or empty")
                df = df.iloc[1:].reset_index(drop=True)
                rows_skipped_at_start += 1
            else:
                break
        
        if rows_skipped_at_start > 0:
            logger.info(f"Skipped {rows_skipped_at_start} header-like rows at start")
        
        # Store original column names before normalization
        original_columns = list(df.columns)
        logger.debug(f"Original columns (first 10): {original_columns[:10]}")
        logger.debug(f"DataFrame has {len(df)} rows after header processing")

        # Find metadata columns BEFORE normalization (use original names)
        code_col = None
        name_col = None
        desc_col = None
        group_col = None
        prev_col = None
        comm_col = None

        for col in df.columns:
            col_upper = str(col).upper().strip()
            # Check for food code column (NUMB, Food Code, etc.)
            if code_col is None and (
                col_upper == "NUMB" 
                or col_upper == "FOOD CODE" 
                or col_upper == "CODE"
                or "NUMB" in col_upper
                or (col_upper.startswith("FOOD") and "CODE" in col_upper)
            ):
                code_col = col
            # Check for food name column
            elif name_col is None and (
                col_upper == "NAME"
                or col_upper == "FOOD NAME"
                or (col_upper.startswith("FOOD") and "NAME" in col_upper)
                or (col_upper.startswith("NAME") and col_upper != "NUMB")
            ):
                name_col = col
            # Check for description
            elif desc_col is None and (
                col_upper == "DESC"
                or col_upper == "DESCRIPTION"
                or "DESC" in col_upper
            ):
                desc_col = col
            # Check for group
            elif group_col is None and col_upper == "GROUP":
                group_col = col
            # Check for previous codes
            elif prev_col is None and (
                col_upper == "PREV"
                or col_upper == "PREVIOUS"
                or "PREV" in col_upper
            ):
                prev_col = col
            # Check for comments/references
            elif comm_col is None and (
                col_upper == "COMM"
                or col_upper == "COMMENTS"
                or "COMM" in col_upper
                or "MAIN DATA REFERENCE" in col_upper
            ):
                comm_col = col

        # Now normalize column names for nutrient extraction
        df.columns = [self._normalize_column_name(col) for col in df.columns]
        logger.debug(f"Normalized columns (first 10): {list(df.columns[:10])}")

        # Normalize the metadata column names to match what will be in the DataFrame
        code_col_normalized = self._normalize_column_name(code_col) if code_col else None
        name_col_normalized = self._normalize_column_name(name_col) if name_col else None
        desc_col_normalized = self._normalize_column_name(desc_col) if desc_col else None
        group_col_normalized = self._normalize_column_name(group_col) if group_col else None
        prev_col_normalized = self._normalize_column_name(prev_col) if prev_col else None
        comm_col_normalized = self._normalize_column_name(comm_col) if comm_col else None

        # Now normalize column names for nutrient extraction
        df.columns = [self._normalize_column_name(col) for col in df.columns]
        logger.debug(f"Normalized columns (first 10): {list(df.columns[:10])}")
        logger.debug(f"Using normalized metadata columns - code: {code_col_normalized}, name: {name_col_normalized}")

        if code_col_normalized is None or name_col_normalized is None:
            logger.error(f"Available normalized columns: {list(df.columns)}")
            raise ValueError(f"Could not find required columns (NUMB, NAME) in sheet '{sheet_name}'. Found columns: {list(df.columns[:10])}")

        # Debug: Show first few rows to understand data structure
        logger.debug(f"First 3 rows sample:")
        for i in range(min(3, len(df))):
            row = df.iloc[i]
            code_val = row.get(code_col_normalized, "N/A") if code_col_normalized else "N/A"
            name_val = row.get(name_col_normalized, "N/A") if name_col_normalized else "N/A"
            logger.debug(f"  Row {i}: code={code_val}, name={name_val}")

        metadata_dict: dict[int, FoodMetadata] = {}

        logger.debug(f"Processing {len(df)} rows from sheet '{sheet_name}'")
        rows_processed = 0
        rows_skipped = 0
        skip_reasons = {"no_code": 0, "no_name": 0, "invalid_code": 0, "header_row": 0}

        for idx, row in df.iterrows():
            try:
                # Extract food code (use normalized column name)
                code_value = row.get(code_col_normalized) if code_col_normalized else None
                if code_value is None or pd.isna(code_value):
                    skip_reasons["no_code"] += 1
                    rows_skipped += 1
                    continue

                # Food codes in CoFID are strings with hyphens like "13-145", "16-250"
                # Convert to integer by removing hyphens (e.g., "13-145" -> 13145)
                try:
                    code_str = str(code_value).strip()
                    # Remove hyphens, spaces, and any other non-digit characters
                    # CoFID codes are up to 6 digits, formatted as "XX-XXX" or "XX-XXXX"
                    code_clean = code_str.replace("-", "").replace(" ", "").replace("_", "")
                    if code_clean.isdigit() and len(code_clean) <= 6:
                        food_code = int(code_clean)
                    else:
                        # Log and skip invalid codes
                        logger.debug(f"Skipping row with invalid food code: '{code_str}' (cleaned: '{code_clean}')")
                        skip_reasons["invalid_code"] += 1
                        rows_skipped += 1
                        continue
                except (ValueError, TypeError, AttributeError) as e:
                    logger.debug(f"Error parsing food code '{code_value}': {e}")
                    skip_reasons["invalid_code"] += 1
                    rows_skipped += 1
                    continue

                # Extract name (use normalized column name)
                name_value = row.get(name_col_normalized) if name_col_normalized else None
                if name_value is None or pd.isna(name_value):
                    skip_reasons["no_name"] += 1
                    rows_skipped += 1
                    continue

                food_name = str(name_value).strip()
                if not food_name or food_name.upper() in ("WATER", "TOTNIT", "PROT", "FAT"):
                    skip_reasons["header_row"] += 1
                    rows_skipped += 1
                    continue

                rows_processed += 1

                # Extract optional fields (use normalized column names)
                description = None
                if desc_col_normalized and desc_col_normalized in df.columns:
                    desc_value = row.get(desc_col_normalized)
                    if pd.notna(desc_value):
                        description = str(desc_value).strip() or None

                group = None
                if group_col_normalized and group_col_normalized in df.columns:
                    group_value = row.get(group_col_normalized)
                    if pd.notna(group_value):
                        group = str(group_value).strip() or None

                previous_codes = None
                if prev_col_normalized and prev_col_normalized in df.columns:
                    prev_value = row.get(prev_col_normalized)
                    if pd.notna(prev_value):
                        previous_codes = str(prev_value).strip() or None

                main_data_reference = None
                if comm_col_normalized and comm_col_normalized in df.columns:
                    comm_value = row.get(comm_col_normalized)
                    if pd.notna(comm_value):
                        main_data_reference = str(comm_value).strip() or None

                metadata_dict[food_code] = FoodMetadata(
                    food_code,
                    food_name,
                    group,
                    description,
                    previous_codes,
                    main_data_reference,
                )
            except (ValueError, TypeError) as e:
                rows_skipped += 1
                logger.debug(f"Skipping row {idx} due to error: {e}")
                continue

        logger.info(
            f"Extracted metadata for {len(metadata_dict)} foods from sheet '{sheet_name}' "
            f"(processed {rows_processed} rows, skipped {rows_skipped})"
        )
        if rows_skipped > 0:
            logger.debug(f"Skip reasons: {skip_reasons}")
        if len(metadata_dict) == 0:
            logger.warning(
                f"No foods extracted. Check column matching: code_col={code_col}->{code_col_normalized}, name_col={name_col}->{name_col_normalized}"
            )
            if len(df) > 0:
                sample_row = df.iloc[0]
                logger.warning(
                    f"Sample row data - code_col value: {sample_row.get(code_col_normalized) if code_col_normalized else 'N/A'}, "
                    f"name_col value: {sample_row.get(name_col_normalized) if name_col_normalized else 'N/A'}"
                )
                logger.warning(f"Available normalized columns: {list(df.columns[:15])}")
        return metadata_dict

    def _extract_nutrients_from_sheet(
        self,
        sheet_name: str,
        food_codes: set[int],
    ) -> dict[int, dict[str, NutrientData]]:
        """
        Extract nutrients from a specific sheet for given food codes.

        Args:
            sheet_name: Name of sheet to extract from
            food_codes: Set of food codes to extract nutrients for

        Returns:
            Dictionary mapping food_code to dict of nutrients
        """
        self._load_excel()

        if sheet_name not in self._sheet_names:
            logger.warning(f"Sheet '{sheet_name}' not found, skipping")
            return {}

        # Read sheet
        df_raw = pd.read_excel(self.excel_path, sheet_name=sheet_name, header=None)
        header_row = self._find_header_row(df_raw)

        if header_row is None:
            logger.warning(f"Could not find header row in sheet '{sheet_name}'")
            return {}

        df = pd.read_excel(self.excel_path, sheet_name=sheet_name, header=header_row)
        
        # Skip header-like rows (same as metadata extraction)
        rows_skipped_at_start = 0
        while len(df) > 0:
            first_row = df.iloc[0]
            first_row_values = [str(val).upper().strip() for val in first_row.values[:10] if pd.notna(val)]
            code_val = str(first_row.iloc[0] if len(first_row) > 0 else "").upper().strip()
            name_val = str(first_row.iloc[1] if len(first_row) > 1 else "").upper().strip()
            
            is_header_like = (
                any(keyword in val for val in first_row_values for keyword in ["WATER", "TOTNIT", "PROT", "FAT", "CHO"])
                or code_val in ["WATER", "TOTNIT", "PROT", "FAT", "NUMB", "FOOD CODE"]
                or name_val in ["WATER", "TOTNIT", "PROT", "FAT", "NAME", "FOOD NAME"]
                or (pd.isna(first_row.iloc[0]) and pd.isna(first_row.iloc[1]) if len(first_row) >= 2 else False)
            )
            
            if is_header_like:
                df = df.iloc[1:].reset_index(drop=True)
                rows_skipped_at_start += 1
            else:
                break

        # Find food code column BEFORE normalization (use original names)
        original_columns = list(df.columns)
        code_col_original = None
        for col in df.columns:
            col_upper = str(col).upper().strip()
            if (
                col_upper == "NUMB" 
                or col_upper == "FOOD CODE" 
                or col_upper == "CODE"
                or "NUMB" in col_upper
                or (col_upper.startswith("FOOD") and "CODE" in col_upper)
            ):
                code_col_original = col
                break

        if code_col_original is None:
            logger.warning(f"Could not find food code column in sheet '{sheet_name}'. Available columns: {original_columns[:10]}")
            return {}

        # Normalize column names
        df.columns = [self._normalize_column_name(col) for col in df.columns]
        
        # Get normalized code column name
        code_col_normalized = self._normalize_column_name(code_col_original)
        logger.debug(f"Using food code column '{code_col_original}' -> '{code_col_normalized}' in sheet '{sheet_name}'")

        # Build nutrient map for this sheet
        nutrients_by_food: dict[int, dict[str, NutrientData]] = {}
        
        logger.debug(f"Extracting nutrients from '{sheet_name}' for {len(food_codes)} food codes")
        logger.debug(f"DataFrame has {len(df)} rows after skipping {rows_skipped_at_start} header rows")

        rows_processed = 0
        rows_skipped = 0

        for _, row in df.iterrows():
            try:
                code_value = row.get(code_col_normalized) if code_col_normalized else None
                if code_value is None or pd.isna(code_value):
                    continue

                # Parse food code (handle hyphenated format like "13-145")
                try:
                    code_str = str(code_value).strip()
                    code_clean = code_str.replace("-", "").replace(" ", "").replace("_", "")
                    if code_clean.isdigit() and len(code_clean) <= 6:
                        food_code = int(code_clean)
                    else:
                        continue  # Skip invalid codes
                except (ValueError, TypeError, AttributeError):
                    continue

                if food_code not in food_codes:
                    # Log first few mismatches for debugging
                    if rows_skipped < 3:
                        logger.debug(f"Food code {food_code} from sheet '{sheet_name}' not in metadata food_codes set")
                    continue
                
                # Found a matching food code
                if food_code not in nutrients_by_food:
                    nutrients_by_food[food_code] = {}

                if food_code not in nutrients_by_food:
                    nutrients_by_food[food_code] = {}

                # Extract nutrients from this row
                for col_name, value in row.items():
                    col_normalized = self._normalize_column_name(col_name)

                    # Skip metadata columns
                    if col_normalized in self.METADATA_COLUMNS:
                        continue

                    # Skip empty values
                    if pd.isna(value):
                        continue

                    # Parse value
                    numeric_value, is_trace, is_not_determined = parse_nutrient_value(value)

                    # Skip if no valid value and not special
                    if numeric_value is None and not (is_trace or is_not_determined):
                        continue

                    # Get nutrient mapping
                    mapping = get_nutrient_mapping(col_normalized)
                    if mapping:
                        nutrient = NutrientData(
                            acronym=col_normalized,
                            name=mapping.name,
                            unit=mapping.unit,
                            value=numeric_value,
                            is_trace=is_trace,
                            is_not_determined=is_not_determined,
                        )
                    else:
                        # Unknown nutrient, use column name as fallback
                        nutrient = NutrientData(
                            acronym=col_normalized,
                            name=get_nutrient_name(col_normalized),
                            unit=get_nutrient_unit(col_normalized),
                            value=numeric_value,
                            is_trace=is_trace,
                            is_not_determined=is_not_determined,
                        )

                    nutrients_by_food[food_code][col_normalized] = nutrient
                    rows_processed += 1

            except (ValueError, TypeError) as e:
                rows_skipped += 1
                logger.debug(f"Skipping row in sheet '{sheet_name}' due to error: {e}")
                continue

        logger.info(
            f"Extracted nutrients from sheet '{sheet_name}' for {len(nutrients_by_food)} foods "
            f"(processed {rows_processed} nutrient values, skipped {rows_skipped} rows)"
        )
        if len(nutrients_by_food) == 0 and len(df) > 0:
            logger.warning(
                f"No nutrients extracted from '{sheet_name}'. "
                f"Sample code value: {df.iloc[0].get(code_col_normalized) if code_col_normalized else 'N/A'}"
            )
        return nutrients_by_food

    def parse(self, metadata_sheet: str = "Proximates") -> dict[int, ParsedFood]:
        """
        Parse entire Excel file into structured food data.

        Args:
            metadata_sheet: Sheet name to extract metadata from (default: "Proximates")

        Returns:
            Dictionary mapping food_code to ParsedFood
        """
        logger.info(f"Starting to parse CoFID Excel file: {self.excel_path}")

        # Step 1: Extract food metadata
        metadata_dict = self._extract_food_metadata(metadata_sheet)
        food_codes = set(metadata_dict.keys())

        if not food_codes:
            logger.warning("No food metadata found")
            return {}

        # Step 2: Extract nutrients from all sheets
        all_nutrients: dict[int, dict[str, NutrientData]] = {}
        for food_code in food_codes:
            all_nutrients[food_code] = {}

        for sheet_name in self._sheet_names:
            if sheet_name == metadata_sheet:
                # Already processed metadata, extract nutrients from it too
                nutrients = self._extract_nutrients_from_sheet(sheet_name, food_codes)
            else:
                nutrients = self._extract_nutrients_from_sheet(sheet_name, food_codes)

            # Merge nutrients
            for food_code, nutrient_dict in nutrients.items():
                if food_code in all_nutrients:
                    all_nutrients[food_code].update(nutrient_dict)

        # Step 3: Combine metadata and nutrients
        parsed_foods: dict[int, ParsedFood] = {}
        for food_code, metadata in metadata_dict.items():
            parsed_food = ParsedFood(metadata=metadata, nutrients=all_nutrients.get(food_code, {}))
            parsed_foods[food_code] = parsed_food

        logger.info(f"Successfully parsed {len(parsed_foods)} foods")
        return parsed_foods

    def save_to_json(self, parsed_foods: dict[int, ParsedFood], output_path: Path | str) -> None:
        """
        Save parsed food data to JSON file (intermediary format).

        This allows separation of parsing from database insertion.

        Args:
            parsed_foods: Dictionary of parsed food data
            output_path: Path to save JSON file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to JSON-serializable format
        json_data = {}
        for food_code, parsed_food in parsed_foods.items():
            food_dict = {
                "metadata": asdict(parsed_food.metadata),
                "nutrients": {
                    acronym: {
                        "acronym": nutrient.acronym,
                        "name": nutrient.name,
                        "unit": nutrient.unit,
                        "value": nutrient.value,
                        "is_trace": nutrient.is_trace,
                        "is_not_determined": nutrient.is_not_determined,
                    }
                    for acronym, nutrient in parsed_food.nutrients.items()
                },
            }
            json_data[str(food_code)] = food_dict

        with output_path.open("w", encoding="utf-8") as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved parsed data to {output_path} ({len(parsed_foods)} foods)")

    @staticmethod
    def load_from_json(json_path: Path | str) -> dict[int, ParsedFood]:
        """
        Load parsed food data from JSON file (intermediary format).

        This allows loading previously parsed data without re-parsing Excel.

        Args:
            json_path: Path to JSON file

        Returns:
            Dictionary mapping food_code to ParsedFood
        """
        json_path = Path(json_path)

        if not json_path.exists():
            raise FileNotFoundError(f"JSON file not found: {json_path}")

        with json_path.open("r", encoding="utf-8") as f:
            json_data = json.load(f)

        parsed_foods: dict[int, ParsedFood] = {}

        for food_code_str, food_dict in json_data.items():
            food_code = int(food_code_str)
            metadata_dict = food_dict["metadata"]
            nutrients_dict = food_dict["nutrients"]

            # Reconstruct metadata
            metadata = FoodMetadata(
                food_code=metadata_dict["food_code"],
                name=metadata_dict["name"],
                group=metadata_dict.get("group"),
                description=metadata_dict.get("description"),
                previous_codes=metadata_dict.get("previous_codes"),
                main_data_reference=metadata_dict.get("main_data_reference"),
            )

            # Reconstruct nutrients
            nutrients = {}
            for nutrient_dict in nutrients_dict.values():
                nutrient = NutrientData(
                    acronym=nutrient_dict["acronym"],
                    name=nutrient_dict["name"],
                    unit=nutrient_dict["unit"],
                    value=nutrient_dict.get("value"),
                    is_trace=nutrient_dict.get("is_trace", False),
                    is_not_determined=nutrient_dict.get("is_not_determined", False),
                )
                nutrients[nutrient.acronym] = nutrient

            parsed_foods[food_code] = ParsedFood(metadata=metadata, nutrients=nutrients)

        logger.info(f"Loaded parsed data from {json_path} ({len(parsed_foods)} foods)")
        return parsed_foods

