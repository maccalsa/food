"""Unit tests for utility functions."""

from decimal import Decimal
import pytest

from app.utils.conversions import convert_to_grams, ml_to_grams, scale_nutrient_value
from app.utils.validators import IngredientInput, validate_positive_amount


class TestConversions:
    """Tests for conversion utilities."""

    def test_ml_to_grams_water(self) -> None:
        """Test ml to grams conversion for water."""
        assert ml_to_grams(Decimal("100"), "water") == Decimal("100")

    def test_ml_to_grams_oil(self) -> None:
        """Test ml to grams conversion for oil."""
        result = ml_to_grams(Decimal("100"), "olive oil")
        expected = Decimal("91")  # 100 * 0.91
        assert abs(result - expected) < Decimal("0.1")

    def test_convert_to_grams_g(self) -> None:
        """Test conversion when already in grams."""
        assert convert_to_grams(Decimal("100"), "g") == Decimal("100")

    def test_convert_to_grams_kg(self) -> None:
        """Test kg to grams conversion."""
        assert convert_to_grams(Decimal("1"), "kg") == Decimal("1000")

    def test_convert_to_grams_ml(self) -> None:
        """Test ml to grams conversion."""
        result = convert_to_grams(Decimal("100"), "ml", "water")
        assert result == Decimal("100")

    def test_convert_to_grams_oz(self) -> None:
        """Test oz to grams conversion."""
        result = convert_to_grams(Decimal("1"), "oz")
        expected = Decimal("28.3495")
        assert abs(result - expected) < Decimal("0.001")

    def test_convert_to_grams_cup(self) -> None:
        """Test cup to grams conversion."""
        result = convert_to_grams(Decimal("1"), "cup", "water")
        # 1 cup = 240 ml = 240 g (for water)
        assert abs(result - Decimal("240")) < Decimal("1")

    def test_scale_nutrient_value(self) -> None:
        """Test nutrient value scaling."""
        # 50g of food with 10g per 100g should give 5g
        result = scale_nutrient_value(Decimal("10"), Decimal("50"))
        assert result == Decimal("5")

    def test_scale_nutrient_value_zero(self) -> None:
        """Test nutrient value scaling with zero amount."""
        result = scale_nutrient_value(Decimal("10"), Decimal("0"))
        assert result == Decimal("0")


class TestValidators:
    """Tests for validation utilities."""

    def test_ingredient_input_valid(self) -> None:
        """Test valid ingredient input."""
        ingredient = IngredientInput(name="broccoli", amount=150, unit="g")
        assert ingredient.name == "broccoli"
        assert ingredient.amount == Decimal("150")
        assert ingredient.unit == "g"

    def test_ingredient_input_invalid_unit(self) -> None:
        """Test ingredient input with invalid unit."""
        with pytest.raises(ValueError, match="Invalid unit"):
            IngredientInput(name="broccoli", amount=150, unit="invalid")

    def test_ingredient_input_negative_amount(self) -> None:
        """Test ingredient input with negative amount."""
        with pytest.raises(ValueError, match="must be positive"):
            IngredientInput(name="broccoli", amount=-10, unit="g")

    def test_ingredient_input_empty_name(self) -> None:
        """Test ingredient input with empty name."""
        with pytest.raises(ValueError, match="cannot be empty"):
            IngredientInput(name="", amount=150, unit="g")

    def test_validate_positive_amount_valid(self) -> None:
        """Test validation of positive amount."""
        assert validate_positive_amount(Decimal("100")) == Decimal("100")

    def test_validate_positive_amount_invalid(self) -> None:
        """Test validation of negative amount."""
        with pytest.raises(ValueError, match="must be positive"):
            validate_positive_amount(Decimal("-10"))

