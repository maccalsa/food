"""Pydantic schemas for meal calculation requests and responses."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.utils.validators import IngredientInput


class MealCalculationRequest(BaseModel):
    """Request schema for meal nutrition calculation."""

    ingredients: list[IngredientInput] = Field(
        ...,
        min_length=1,
        description="List of ingredients with amounts and units",
    )

    @field_validator("ingredients")
    @classmethod
    def validate_ingredients(cls, v: list[IngredientInput]) -> list[IngredientInput]:
        """Validate ingredients list."""
        if not v:
            raise ValueError("At least one ingredient is required")
        return v


class NutritionValue(BaseModel):
    """Nutrition value schema."""

    value: float = Field(..., description="Nutrition value")
    unit: str = Field(default="g", description="Unit of measurement")


class IngredientNutrition(BaseModel):
    """Nutrition breakdown for a single ingredient."""

    name: str = Field(..., description="Ingredient name")
    amount_g: float = Field(..., description="Amount in grams")
    amount: float = Field(..., description="Original amount")
    unit: str = Field(..., description="Original unit")
    nutrition: dict[str, float] = Field(
        ...,
        description="Nutrition values for this ingredient",
    )


class DiabetesSummary(BaseModel):
    """Diabetes-specific nutrition summary."""

    total_carbs_g: float = Field(..., description="Total carbohydrates in grams")
    fibre_g: float = Field(..., description="Fibre in grams")
    net_carbs_g: float = Field(..., description="Net carbohydrates (carbs - fibre) in grams")


class MealCalculationResponse(BaseModel):
    """Response schema for meal nutrition calculation."""

    total_nutrition: dict[str, float] = Field(
        ...,
        description="Total nutrition values aggregated across all ingredients",
    )
    ingredients: list[IngredientNutrition] = Field(
        ...,
        description="Nutrition breakdown per ingredient",
    )
    diabetes_summary: DiabetesSummary = Field(
        ...,
        description="Diabetes-specific nutrition summary",
    )

    model_config = {"json_schema_extra": {"example": {
        "total_nutrition": {
            "energy_kcal": 450.5,
            "carbohydrate_g": 12.3,
            "sugars_g": 2.1,
            "fibre_g": 5.2,
            "fat_g": 18.7,
            "protein_g": 65.2,
            "salt_g": 0.8,
        },
        "ingredients": [
            {
                "name": "broccoli",
                "amount_g": 150.0,
                "amount": 150.0,
                "unit": "g",
                "nutrition": {
                    "energy_kcal": 45.0,
                    "carbohydrate_g": 2.25,
                    "fibre_g": 3.9,
                    "protein_g": 4.2,
                },
            },
        ],
        "diabetes_summary": {
            "total_carbs_g": 12.3,
            "fibre_g": 5.2,
            "net_carbs_g": 7.1,
        },
    }}}

