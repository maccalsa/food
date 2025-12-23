"""Meal calculation endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DatabaseSession
from app.schemas.meal import MealCalculationRequest, MealCalculationResponse
from app.services.nutrition_service import (
    NutritionCalculationError,
    calculate_meal_nutrition,
)

router = APIRouter(prefix="/meals", tags=["meals"])


@router.post(
    "/calculate",
    response_model=MealCalculationResponse,
    status_code=status.HTTP_200_OK,
    summary="Calculate meal nutrition",
    description="Calculate nutritional values for a meal from a list of ingredients",
)
async def calculate_meal_nutrition_endpoint(
    request: MealCalculationRequest,
    session: DatabaseSession,
) -> MealCalculationResponse:
    """
    Calculate total nutrition for a meal.

    Args:
        request: Meal calculation request with ingredients
        session: Database session

    Returns:
        Meal calculation response with total nutrition and breakdown

    Raises:
        HTTPException: If calculation fails or food not found
    """
    try:
        result = await calculate_meal_nutrition(session, request.ingredients)
        return MealCalculationResponse(**result)
    except NutritionCalculationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}",
        ) from e

