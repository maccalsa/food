"""Food lookup and search service."""

import re
from typing import TYPE_CHECKING

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.food import Food

if TYPE_CHECKING:
    from app.models.nutrient import Nutrient


def _calculate_relevance_score(query: str, food_name: str) -> tuple[int, str]:
    """
    Calculate relevance score for a food name against a query using multi-tier scoring.

    Returns:
        Tuple of (score, match_type) where score is 0-100 and match_type describes the match
    """
    query_lower = query.lower().strip()
    name_lower = food_name.lower().strip()

    # Tier 1: Exact match (case-insensitive)
    if name_lower == query_lower:
        return 100, "exact"

    # Tier 2: Starts with query
    if name_lower.startswith(query_lower):
        # Bonus for shorter names (more specific)
        length_bonus = max(0, 10 - len(name_lower) // 10)
        score = 95 - length_bonus
        return int(score), "starts_with"

    # Tier 3: Word boundary match (query matches at start of a word)
    # Pattern: word boundary or start of string, then query, then word boundary or end
    word_boundary_pattern = rf"\b{re.escape(query_lower)}\b"
    if re.search(word_boundary_pattern, name_lower):
        # Check if it's at the start of a word
        start_of_word_pattern = rf"^|\s{re.escape(query_lower)}\b"
        if re.search(start_of_word_pattern, name_lower):
            score = 90
        else:
            score = 85
        return score, "word_boundary"

    # Tier 4: Contains as whole word (anywhere)
    if re.search(word_boundary_pattern, name_lower):
        # Position matters - earlier is better
        match_pos = name_lower.find(query_lower)
        position_penalty = min(15, match_pos // 5)
        score = 80 - position_penalty
        return int(score), "whole_word"

    # Tier 5: Contains substring (partial match)
    if query_lower in name_lower:
        # Use fuzz.ratio for better substring scoring
        ratio_score = fuzz.ratio(query_lower, name_lower)
        # Position matters - earlier is better
        match_pos = name_lower.find(query_lower)
        position_penalty = min(20, match_pos // 3)
        score = max(50, ratio_score - position_penalty)
        return int(score), "substring"

    # Tier 6: Fuzzy similarity match
    ratio_score = fuzz.ratio(query_lower, name_lower)
    partial_score = fuzz.partial_ratio(query_lower, name_lower)
    # Use weighted combination
    combined_score = (ratio_score * 0.6 + partial_score * 0.4)
    if combined_score >= 60:
        return int(combined_score), "fuzzy"
    elif combined_score >= 40:
        return int(combined_score), "fuzzy_low"

    return 0, "no_match"


async def search_foods(
    session: AsyncSession,
    query: str,
    limit: int = 10,
    min_score: int = 60,
) -> list[Food]:
    """
    Search for foods using multi-tier relevance scoring.

    Scoring tiers (highest to lowest priority):
    1. Exact match (100)
    2. Starts with query (90-95)
    3. Word boundary match (80-90)
    4. Contains as whole word (70-80)
    5. Contains substring (50-70)
    6. Fuzzy match (40-60)

    Args:
        session: Database session
        query: Search query
        limit: Maximum number of results
        min_score: Minimum relevance score (0-100)

    Returns:
        List of matching Food objects, sorted by relevance score (highest first)
    """
    if not query or not query.strip():
        return []

    query_normalized = query.strip()

    # Get all foods (for small datasets, this is fine; for large datasets, use full-text search)
    result = await session.execute(
        select(Food).options(selectinload(Food.nutrients))
    )
    all_foods = result.scalars().all()

    # Calculate relevance scores for all foods
    scored_foods: list[tuple[Food, int, str]] = []
    for food in all_foods:
        score, match_type = _calculate_relevance_score(query_normalized, food.name)
        if score >= min_score:
            scored_foods.append((food, score, match_type))

    # Sort by score (descending), then by name length (shorter = more specific)
    scored_foods.sort(key=lambda x: (-x[1], len(x[0].name)))

    # Return top results
    matched_foods = [food for food, score, _ in scored_foods[:limit]]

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

