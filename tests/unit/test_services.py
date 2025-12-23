"""Unit tests for services."""

from decimal import Decimal
import pytest

from app.services.nutrition_service import (
    NutritionCalculationError,
    calculate_diabetes_summary,
    calculate_ingredient_nutrition,
)
from app.utils.validators import IngredientInput


class TestNutritionService:
    """Tests for nutrition service."""

    @pytest.mark.asyncio
    async def test_calculate_ingredient_nutrition(
        self,
        db_session,
        sample_food,
    ) -> None:
        """Test calculating nutrition for a single ingredient."""
        nutrition = await calculate_ingredient_nutrition(
            db_session,
            "Broccoli, raw",
            Decimal("150"),
            "g",
        )

        assert "energy_kcal" in nutrition
        assert "carbohydrate_g" in nutrition
        assert "fibre_g" in nutrition

        # 150g of broccoli with 34 kcal per 100g = 51 kcal
        expected_energy = Decimal("51.0")  # 150 * 34 / 100
        assert abs(nutrition["energy_kcal"] - expected_energy) < Decimal("0.1")

    @pytest.mark.asyncio
    async def test_calculate_ingredient_nutrition_food_not_found(
        self,
        db_session,
    ) -> None:
        """Test calculation with non-existent food."""
        with pytest.raises(NutritionCalculationError, match="Food not found"):
            await calculate_ingredient_nutrition(
                db_session,
                "Non-existent food",
                Decimal("100"),
                "g",
            )

    @pytest.mark.asyncio
    async def test_calculate_ingredient_nutrition_unit_conversion(
        self,
        db_session,
        sample_food,
    ) -> None:
        """Test calculation with unit conversion."""
        # 1 kg = 1000g
        nutrition = await calculate_ingredient_nutrition(
            db_session,
            "Broccoli, raw",
            Decimal("1"),
            "kg",
        )

        # Should have 10x the values (1000g vs 100g)
        assert nutrition["energy_kcal"] > Decimal("300")  # 34 * 10 = 340

    def test_calculate_diabetes_summary(self) -> None:
        """Test diabetes summary calculation."""
        nutrition = {
            "carbohydrate_g": Decimal("50"),
            "fibre_g": Decimal("10"),
        }

        summary = calculate_diabetes_summary(nutrition)

        assert summary["total_carbs_g"] == 50.0
        assert summary["fibre_g"] == 10.0
        assert summary["net_carbs_g"] == 40.0

    def test_calculate_diabetes_summary_missing_values(self) -> None:
        """Test diabetes summary with missing values."""
        nutrition = {}

        summary = calculate_diabetes_summary(nutrition)

        assert summary["total_carbs_g"] == 0.0
        assert summary["fibre_g"] == 0.0
        assert summary["net_carbs_g"] == 0.0

