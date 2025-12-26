"""Food search endpoints."""

from fastapi import APIRouter, Query

from app.api.dependencies import DatabaseSession
from app.schemas.food import FoodSchema, FoodSearchResponse, NutrientSchema
from app.services.food_service import get_food_by_id, search_foods

router = APIRouter(prefix="/foods", tags=["foods"])


@router.get(
    "/search",
    response_model=FoodSearchResponse,
    summary="Search foods",
    description="Search for foods using multi-tier relevance scoring. Prioritizes exact matches, "
    "starts-with matches, and word-boundary matches over substring matches.",
)
async def search_foods_endpoint(
    session: DatabaseSession,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(default=10, ge=1, le=100, description="Maximum number of results"),
    min_score: int = Query(default=60, ge=0, le=100, description="Minimum relevance score (0-100)"),
) -> FoodSearchResponse:
    """
    Search for foods by name using multi-tier relevance scoring.

    Scoring prioritizes (highest to lowest):
    1. Exact matches
    2. Names starting with query
    3. Word boundary matches
    4. Whole word matches
    5. Substring matches
    6. Fuzzy similarity matches

    Args:
        q: Search query
        limit: Maximum number of results
        min_score: Minimum relevance score (0-100)
        session: Database session

    Returns:
        Food search response with matching foods, sorted by relevance
    """
    foods = await search_foods(session, q, limit=limit, min_score=min_score)

    # Convert foods to schemas, handling nested nutrients
    food_schemas: list[FoodSchema] = []
    for food in foods:
        food_schema = FoodSchema(
            id=food.id,
            food_code=food.food_code,
            name=food.name,
            group=food.group,
            category=food.category,
            description=food.description,
            previous_codes=food.previous_codes,
            main_data_reference=food.main_data_reference,
            created_at=food.created_at,
            nutrients=[
                NutrientSchema(
                    nutrient_name=nutrient.nutrient_name,
                    nutrient_acronym=nutrient.nutrient_acronym,
                    value_per_100g=(
                        float(nutrient.value_per_100g) if nutrient.value_per_100g is not None else None
                    ),
                    unit=nutrient.unit,
                    is_trace=nutrient.is_trace,
                    is_not_determined=nutrient.is_not_determined,
                )
                for nutrient in food.nutrients
            ],
        )
        food_schemas.append(food_schema)

    return FoodSearchResponse(
        foods=food_schemas,
        count=len(foods),
        query=q,
    )


@router.get(
    "/{food_id}",
    response_model=FoodSchema,
    summary="Get food by ID",
    description="Get detailed information about a specific food",
)
async def get_food_endpoint(
    food_id: int,
    session: DatabaseSession,
) -> FoodSchema:
    """
    Get food by ID.

    Args:
        food_id: Food ID
        session: Database session

    Returns:
        Food schema

    Raises:
        HTTPException: If food not found
    """
    from fastapi import HTTPException, status

    food = await get_food_by_id(session, food_id)

    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food with ID {food_id} not found",
        )

    # Convert food to schema, handling nested nutrients
    return FoodSchema(
        id=food.id,
        food_code=food.food_code,
        name=food.name,
        group=food.group,
        category=food.category,
        description=food.description,
        previous_codes=food.previous_codes,
        main_data_reference=food.main_data_reference,
        created_at=food.created_at,
        nutrients=[
            NutrientSchema(
                nutrient_name=nutrient.nutrient_name,
                nutrient_acronym=nutrient.nutrient_acronym,
                value_per_100g=(
                    float(nutrient.value_per_100g) if nutrient.value_per_100g is not None else None
                ),
                unit=nutrient.unit,
                is_trace=nutrient.is_trace,
                is_not_determined=nutrient.is_not_determined,
            )
            for nutrient in food.nutrients
        ],
    )

