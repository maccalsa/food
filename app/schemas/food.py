"""Pydantic schemas for food-related requests and responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class NutrientSchema(BaseModel):
    """Nutrient schema."""

    nutrient_name: str = Field(..., description="Nutrient name")
    nutrient_acronym: str | None = Field(None, description="CoFID acronym")
    value_per_100g: float | None = Field(None, description="Value per 100g")
    unit: str = Field(..., description="Unit of measurement")
    is_trace: bool = Field(False, description="True if value is trace amount")
    is_not_determined: bool = Field(False, description="True if value is not determined")

    model_config = {"from_attributes": True}


class FoodSchema(BaseModel):
    """Food schema."""

    id: int = Field(..., description="Food ID")
    food_code: int = Field(..., description="CoFID food code (unique identifier)")
    name: str = Field(..., description="Food name")
    group: str | None = Field(None, description="Food sub-group code")
    category: str | None = Field(None, description="Food category")
    description: str | None = Field(None, description="Food description")
    previous_codes: str | None = Field(None, description="Previous food codes from earlier editions")
    main_data_reference: str | None = Field(None, description="Main data source reference")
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
                "food_code": 11001,
                "name": "Broccoli, raw",
                "group": "DG",
                "category": "Vegetables",
                "description": None,
                "previous_codes": None,
                "main_data_reference": None,
                "created_at": "2024-01-01T00:00:00",
                "nutrients": [
                    {
                        "nutrient_name": "energy_kcal",
                        "nutrient_acronym": "KCALS",
                        "value_per_100g": 34.0,
                        "unit": "kcal",
                        "is_trace": False,
                        "is_not_determined": False,
                    },
                    {
                        "nutrient_name": "carbohydrate",
                        "nutrient_acronym": "CHO",
                        "value_per_100g": 1.5,
                        "unit": "g",
                        "is_trace": False,
                        "is_not_determined": False,
                    },
                ],
            },
        ],
        "count": 1,
        "query": "broccoli",
    }}}

