"""Unit conversion utilities."""

from decimal import Decimal
from typing import Literal

# Density table for ml to grams conversion (g/ml)
DENSITY_TABLE: dict[str, Decimal] = {
    "water": Decimal("1.00"),
    "milk": Decimal("1.03"),
    "olive_oil": Decimal("0.91"),
    "vegetable_oil": Decimal("0.92"),
    "butter": Decimal("0.91"),
    "honey": Decimal("1.42"),
    "syrup": Decimal("1.33"),
    "maple_syrup": Decimal("1.33"),
    "cream": Decimal("1.00"),
    "stock": Decimal("1.00"),
    "broth": Decimal("1.00"),
    "vinegar": Decimal("1.00"),
}

# Common ingredient name mappings to density keys
INGREDIENT_DENSITY_MAP: dict[str, str] = {
    "water": "water",
    "milk": "milk",
    "olive oil": "olive_oil",
    "olive_oil": "olive_oil",
    "vegetable oil": "vegetable_oil",
    "vegetable_oil": "vegetable_oil",
    "sunflower oil": "vegetable_oil",
    "rapeseed oil": "vegetable_oil",
    "butter": "butter",
    "honey": "honey",
    "syrup": "syrup",
    "maple syrup": "maple_syrup",
    "maple_syrup": "maple_syrup",
    "cream": "cream",
    "stock": "stock",
    "broth": "broth",
    "chicken stock": "stock",
    "beef stock": "stock",
    "vegetable stock": "stock",
    "vinegar": "vinegar",
}

Unit = Literal["g", "kg", "ml", "l", "oz", "lb", "cup", "tbsp", "tsp"]


def ml_to_grams(ml: Decimal, ingredient_name: str | None = None) -> Decimal:
    """
    Convert milliliters to grams using density table.

    Args:
        ml: Volume in milliliters
        ingredient_name: Optional ingredient name for density lookup

    Returns:
        Weight in grams
    """
    if ingredient_name:
        ingredient_lower = ingredient_name.lower().strip()
        density_key = INGREDIENT_DENSITY_MAP.get(ingredient_lower)

        if density_key and density_key in DENSITY_TABLE:
            density = DENSITY_TABLE[density_key]
            return ml * density

    # Default to water density if not found
    return ml * DENSITY_TABLE["water"]


def convert_to_grams(amount: Decimal, unit: Unit, ingredient_name: str | None = None) -> Decimal:
    """
    Convert various units to grams.

    Args:
        amount: Amount to convert
        unit: Unit of the amount
        ingredient_name: Optional ingredient name for ml→g conversion

    Returns:
        Amount in grams

    Raises:
        ValueError: If unit is not supported
    """
    unit_lower = unit.lower()

    if unit_lower == "g":
        return amount
    elif unit_lower == "kg":
        return amount * Decimal("1000")
    elif unit_lower == "ml":
        return ml_to_grams(amount, ingredient_name)
    elif unit_lower == "l":
        return ml_to_grams(amount * Decimal("1000"), ingredient_name)
    elif unit_lower == "oz":
        # 1 oz = 28.3495 g
        return amount * Decimal("28.3495")
    elif unit_lower == "lb":
        # 1 lb = 453.592 g
        return amount * Decimal("453.592")
    elif unit_lower == "cup":
        # 1 US cup ≈ 240 ml, convert to grams
        ml_per_cup = Decimal("240")
        return ml_to_grams(amount * ml_per_cup, ingredient_name)
    elif unit_lower == "tbsp":
        # 1 tbsp ≈ 15 ml
        ml_per_tbsp = Decimal("15")
        return ml_to_grams(amount * ml_per_tbsp, ingredient_name)
    elif unit_lower == "tsp":
        # 1 tsp ≈ 5 ml
        ml_per_tsp = Decimal("5")
        return ml_to_grams(amount * ml_per_tsp, ingredient_name)
    else:
        raise ValueError(f"Unsupported unit: {unit}")


def scale_nutrient_value(value_per_100g: Decimal, amount_g: Decimal) -> Decimal:
    """
    Scale nutrient value from per-100g to actual amount.

    Args:
        value_per_100g: Nutrient value per 100g
        amount_g: Actual amount in grams

    Returns:
        Scaled nutrient value
    """
    return (amount_g / Decimal("100")) * value_per_100g

