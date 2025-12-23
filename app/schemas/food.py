"""Pydantic schemas for food-related requests and responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class NutrientSchema(BaseModel):
    """Nutrient schema."""

    nutrient_name: str = Field(..., description="Nutrient name")
    value_per_100g: float = Field(..., description="Value per 100g")
    unit: str = Field(..., description="Unit of measurement")


class FoodSchema(BaseModel):
    """Food schema."""

    id: int = Field(..., description="Food ID")
    name: str = Field(..., description="Food name")
    category: str | None = Field(None, description="Food category")
    description: str | None = Field(None, description="Food description")
    created_at: datetime = Field(..., description="Creation timestamp")
    nutrients: list[NutrientSchema] = Field(
        default_factory=list,
        description="List of nutrients",
    )

    model_config = {"from_attributes": True}


class FoodSearchResponse(BaseModel):
    """Response schema for food search."""

    foods: list[FoodSchema] = Field(..., description="List of matching foods")
    count: int = Field(..., description="Number of results")
    query: str = Field(..., description="Search query")

    model_config = {"json_schema_extra": {"example": {
        "foods": [
            {
                "id": 1,
                "name": "Broccoli, raw",
                "category": "Vegetables",
                "description": None,
                "created_at": "2024-01-01T00:00:00",
                "nutrients": [
                    {
                        "nutrient_name": "energy_kcal",
                        "value_per_100g": 34.0,
                        "unit": "kcal",
                    },
                    {
                        "nutrient_name": "carbohydrate_g",
                        "value_per_100g": 1.5,
                        "unit": "g",
                    },
                ],
            },
        ],
        "count": 1,
        "query": "broccoli",
    }}}

