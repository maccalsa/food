"""Input validation utilities."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator


def validate_positive_amount(value: Decimal | float | int) -> Decimal:
    """
    Validate that amount is positive.

    Args:
        value: Amount to validate

    Returns:
        Decimal amount

    Raises:
        ValueError: If amount is not positive
    """
    decimal_value = Decimal(str(value))
    if decimal_value <= 0:
        raise ValueError("Amount must be positive")
    return decimal_value


def normalize_food_name(name: str) -> str:
    """
    Normalize food name for searching.

    Args:
        name: Food name

    Returns:
        Normalized name
    """
    return name.strip().lower()


class IngredientInput(BaseModel):
    """Input model for ingredient."""

    name: str = Field(..., description="Ingredient name")
    amount: Decimal | float = Field(..., description="Amount of ingredient")
    unit: str = Field(default="g", description="Unit of measurement")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate ingredient name."""
        if not v or not v.strip():
            raise ValueError("Ingredient name cannot be empty")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Any) -> Decimal:
        """Validate and convert amount to Decimal."""
        try:
            decimal_value = Decimal(str(v))
            if decimal_value <= 0:
                raise ValueError("Amount must be positive")
            return decimal_value
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid amount: {e}") from e

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str) -> str:
        """Validate unit."""
        valid_units = {"g", "kg", "ml", "l", "oz", "lb", "cup", "tbsp", "tsp"}
        unit_lower = v.lower().strip()
        if unit_lower not in valid_units:
            raise ValueError(
                f"Invalid unit: {v}. Must be one of: {', '.join(valid_units)}"
            )
        return unit_lower

