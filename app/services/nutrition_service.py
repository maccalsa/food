"""Nutrition calculation service."""

from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.food import Food
from app.models.nutrient import Nutrient
from app.services.food_service import get_food_by_name
from app.utils.conversions import convert_to_grams, scale_nutrient_value

if TYPE_CHECKING:
    from app.utils.validators import IngredientInput
else:
    from app.utils.validators import IngredientInput


class NutritionCalculationError(Exception):
    """Exception raised during nutrition calculation."""

    pass


async def calculate_ingredient_nutrition(
    session: AsyncSession,
    ingredient_name: str,
    amount: Decimal,
    unit: str,
) -> dict[str, Decimal]:
    """
    Calculate nutrition for a single ingredient.

    Args:
        session: Database session
        ingredient_name: Name of the ingredient
        amount: Amount of ingredient
        unit: Unit of measurement

    Returns:
        Dictionary mapping nutrient names to values

    Raises:
        NutritionCalculationError: If food not found or calculation fails
    """
    # Lookup food
    food = await get_food_by_name(session, ingredient_name)

    if not food:
        raise NutritionCalculationError(
            f"Food not found: {ingredient_name}. "
            "Please check the name or use the search endpoint to find similar foods."
        )

    # Convert amount to grams
    try:
        from app.utils.conversions import Unit
        amount_g = convert_to_grams(amount, cast(Unit, unit), ingredient_name)
    except ValueError as e:
        raise NutritionCalculationError(f"Unit conversion failed: {e}") from e

    # Calculate nutrition
    nutrition: dict[str, Decimal] = {}

    for nutrient in food.nutrients:
        scaled_value = scale_nutrient_value(
            Decimal(str(nutrient.value_per_100g)),
            amount_g,
        )
        nutrition[nutrient.nutrient_name] = scaled_value

    return nutrition


async def calculate_meal_nutrition(
    session: AsyncSession,
    ingredients: list["IngredientInput"],
) -> dict[str, Any]:
    """
    Calculate total nutrition for a meal from multiple ingredients.

    Args:
        session: Database session
        ingredients: List of ingredients with amounts and units

    Returns:
        Dictionary containing total nutrition and per-ingredient breakdown

    Raises:
        NutritionCalculationError: If calculation fails
    """
    total_nutrition: dict[str, Decimal] = {}
    ingredient_nutritions: list[dict[str, Any]] = []

    # Process all ingredients in parallel
    import asyncio

    tasks = [
        calculate_ingredient_nutrition(
            session,
            ingredient.name,
            Decimal(str(ingredient.amount)),
            ingredient.unit,
        )
        for ingredient in ingredients
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Aggregate results
    for idx, (ingredient, result) in enumerate(zip(ingredients, results)):
        if isinstance(result, Exception):
            raise NutritionCalculationError(
                f"Failed to calculate nutrition for ingredient '{ingredient.name}': {result}"
            ) from result

        # Type narrowing: result is dict[str, Decimal] at this point
        ingredient_nutrition: dict[str, Decimal] = cast(dict[str, Decimal], result)

        # Add to ingredient breakdown
        from app.utils.conversions import Unit
        amount_g = convert_to_grams(
            Decimal(str(ingredient.amount)),
            cast(Unit, ingredient.unit),
            ingredient.name,
        )
        ingredient_nutritions.append(
            {
                "name": ingredient.name,
                "amount_g": float(amount_g),
                "amount": float(ingredient.amount),
                "unit": ingredient.unit,
                "nutrition": {
                    nutrient_name: float(value)
                    for nutrient_name, value in ingredient_nutrition.items()
                },
            }
        )

        # Aggregate into total
        for nutrient_name, value in ingredient_nutrition.items():
            if nutrient_name not in total_nutrition:
                total_nutrition[nutrient_name] = Decimal("0")
            total_nutrition[nutrient_name] += value

    # Calculate diabetes summary
    diabetes_summary = calculate_diabetes_summary(total_nutrition)

    return {
        "total_nutrition": {
            nutrient_name: float(value) for nutrient_name, value in total_nutrition.items()
        },
        "ingredients": ingredient_nutritions,
        "diabetes_summary": diabetes_summary,
    }


def calculate_diabetes_summary(nutrition: dict[str, Decimal]) -> dict[str, float]:
    """
    Calculate diabetes-specific nutrition summary.

    Args:
        nutrition: Total nutrition dictionary

    Returns:
        Dictionary with diabetes summary (total carbs, fibre, net carbs)
    """
    total_carbs = nutrition.get("carbohydrate_g", Decimal("0"))
    fibre = nutrition.get("fibre_g", Decimal("0"))
    net_carbs = total_carbs - fibre

    return {
        "total_carbs_g": float(total_carbs),
        "fibre_g": float(fibre),
        "net_carbs_g": float(max(net_carbs, Decimal("0"))),  # Ensure non-negative
    }

