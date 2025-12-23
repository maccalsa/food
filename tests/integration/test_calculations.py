"""Integration tests for calculation accuracy."""

import pytest
from decimal import Decimal


@pytest.mark.asyncio
class TestCalculationAccuracy:
    """Tests for calculation accuracy."""

    async def test_scaling_accuracy(self, client, sample_food) -> None:
        """Test that nutrient values scale correctly."""
        # Test with 200g (should be 2x per-100g values)
        payload = {
            "ingredients": [
                {"name": "Broccoli, raw", "amount": 200, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        ingredient_nutrition = data["ingredients"][0]["nutrition"]

        # 200g should have 2x the per-100g values
        # Energy: 34 kcal per 100g = 68 kcal for 200g
        assert abs(ingredient_nutrition["energy_kcal"] - 68.0) < 0.1

    async def test_unit_conversion_accuracy(self, client, sample_food) -> None:
        """Test unit conversion accuracy."""
        # 1 kg = 1000g
        payload = {
            "ingredients": [
                {"name": "Broccoli, raw", "amount": 1, "unit": "kg"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        ingredient = data["ingredients"][0]

        # Should be 1000g
        assert abs(ingredient["amount_g"] - 1000.0) < 0.1

    async def test_aggregation_accuracy(
        self,
        client,
        sample_foods,
    ) -> None:
        """Test that multiple ingredients aggregate correctly."""
        payload = {
            "ingredients": [
                {"name": "Chicken breast, raw", "amount": 100, "unit": "g"},
                {"name": "Apple, raw", "amount": 100, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        total_nutrition = data["total_nutrition"]

        # Should have aggregated values
        assert "energy_kcal" in total_nutrition
        assert total_nutrition["energy_kcal"] > 0

        # Check that total is sum of individual ingredients
        ingredient_energies = [
            ing["nutrition"]["energy_kcal"] for ing in data["ingredients"]
        ]
        total_energy = sum(ingredient_energies)
        assert abs(total_nutrition["energy_kcal"] - total_energy) < 0.1

    async def test_diabetes_summary_calculation(
        self,
        client,
        sample_foods,
    ) -> None:
        """Test diabetes summary calculation."""
        payload = {
            "ingredients": [
                {"name": "Apple, raw", "amount": 100, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        diabetes_summary = data["diabetes_summary"]

        assert "total_carbs_g" in diabetes_summary
        assert "fibre_g" in diabetes_summary
        assert "net_carbs_g" in diabetes_summary

        # Net carbs should be total carbs - fibre
        net_carbs = (
            diabetes_summary["total_carbs_g"] - diabetes_summary["fibre_g"]
        )
        assert abs(diabetes_summary["net_carbs_g"] - net_carbs) < 0.1

