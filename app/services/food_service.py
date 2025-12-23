"""Food lookup and search service."""

from typing import TYPE_CHECKING

from rapidfuzz import fuzz, process
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.food import Food

if TYPE_CHECKING:
    from app.models.nutrient import Nutrient


async def search_foods(
    session: AsyncSession,
    query: str,
    limit: int = 10,
    min_score: int = 60,
) -> list[Food]:
    """
    Search for foods using fuzzy matching.

    Args:
        session: Database session
        query: Search query
        limit: Maximum number of results
        min_score: Minimum fuzzy match score (0-100)

    Returns:
        List of matching Food objects
    """
    if not query or not query.strip():
        return []

    query_normalized = query.strip().lower()

    # Get all foods (for small datasets, this is fine; for large datasets, use full-text search)
    result = await session.execute(
        select(Food).options(selectinload(Food.nutrients))
    )
    all_foods = result.scalars().all()

    # Use rapidfuzz for fuzzy matching
    matches = process.extract(
        query_normalized,
        [food.name for food in all_foods],
        scorer=fuzz.partial_ratio,
        limit=limit,
        score_cutoff=min_score,
    )

    # Create a map of name to food for quick lookup
    food_map = {food.name: food for food in all_foods}

    # Return foods in order of match score
    matched_foods: list[Food] = []
    for name, score, _ in matches:
        if name in food_map:
            matched_foods.append(food_map[name])

    return matched_foods


async def get_food_by_name(
    session: AsyncSession,
    name: str,
    exact: bool = False,
) -> Food | None:
    """
    Get food by name with optional fuzzy matching.

    Args:
        session: Database session
        name: Food name
        exact: If True, perform exact match only

    Returns:
        Food object or None if not found
    """
    name_normalized = name.strip()

    if exact:
        result = await session.execute(
            select(Food)
            .options(selectinload(Food.nutrients))
            .where(Food.name == name_normalized)
        )
        return result.scalar_one_or_none()

    # Try exact match first
    result = await session.execute(
        select(Food)
        .options(selectinload(Food.nutrients))
        .where(Food.name.ilike(f"%{name_normalized}%"))
    )
    food = result.scalar_one_or_none()

    if food:
        return food

    # Fall back to fuzzy search
    foods = await search_foods(session, name_normalized, limit=1, min_score=80)
    return foods[0] if foods else None


async def get_food_by_id(
    session: AsyncSession,
    food_id: int,
) -> Food | None:
    """
    Get food by ID.

    Args:
        session: Database session
        food_id: Food ID

    Returns:
        Food object or None if not found
    """
    result = await session.execute(
        select(Food)
        .options(selectinload(Food.nutrients))
        .where(Food.id == food_id)
    )
    return result.scalar_one_or_none()


async def get_all_foods(
    session: AsyncSession,
    limit: int = 100,
    offset: int = 0,
) -> list[Food]:
    """
    Get all foods with pagination.

    Args:
        session: Database session
        limit: Maximum number of results
        offset: Number of results to skip

    Returns:
        List of Food objects
    """
    result = await session.execute(
        select(Food)
        .options(selectinload(Food.nutrients))
        .limit(limit)
        .offset(offset)
        .order_by(Food.name)
    )
    return list(result.scalars().all())

