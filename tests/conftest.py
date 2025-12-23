"""Pytest configuration and fixtures."""

import asyncio
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.database import Base, get_db
from app.models.food import Food
from app.models.nutrient import Nutrient
from app.main import app


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
)

# Create test session factory
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a test database session.

    Yields:
        AsyncSession: Test database session
    """
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()

    # Drop tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    """
    Create a test client with overridden database dependency.

    Args:
        db_session: Test database session

    Yields:
        TestClient: FastAPI test client
    """
    from httpx import ASGITransport, AsyncClient

    # Override get_db dependency
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    # Cleanup
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_food(db_session: AsyncSession) -> Food:
    """
    Create a sample food with nutrients for testing.

    Args:
        db_session: Test database session

    Returns:
        Food: Sample food object
    """
    food = Food(
        name="Broccoli, raw",
        category="Vegetables",
        description="Raw broccoli",
    )
    db_session.add(food)
    await db_session.flush()

    nutrients = [
        Nutrient(
            food_id=food.id,
            nutrient_name="energy_kcal",
            value_per_100g=34.0,
            unit="kcal",
        ),
        Nutrient(
            food_id=food.id,
            nutrient_name="carbohydrate_g",
            value_per_100g=1.5,
            unit="g",
        ),
        Nutrient(
            food_id=food.id,
            nutrient_name="fibre_g",
            value_per_100g=2.6,
            unit="g",
        ),
        Nutrient(
            food_id=food.id,
            nutrient_name="protein_g",
            value_per_100g=2.8,
            unit="g",
        ),
        Nutrient(
            food_id=food.id,
            nutrient_name="fat_g",
            value_per_100g=0.4,
            unit="g",
        ),
    ]

    for nutrient in nutrients:
        db_session.add(nutrient)

    await db_session.commit()
    await db_session.refresh(food)

    return food


@pytest_asyncio.fixture
async def sample_foods(db_session: AsyncSession) -> list[Food]:
    """
    Create multiple sample foods for testing.

    Args:
        db_session: Test database session

    Returns:
        List of Food objects
    """
    foods_data = [
        {
            "name": "Chicken breast, raw",
            "category": "Meat",
            "nutrients": [
                {"name": "energy_kcal", "value": 165.0, "unit": "kcal"},
                {"name": "protein_g", "value": 31.0, "unit": "g"},
                {"name": "fat_g", "value": 3.6, "unit": "g"},
                {"name": "carbohydrate_g", "value": 0.0, "unit": "g"},
            ],
        },
        {
            "name": "Apple, raw",
            "category": "Fruit",
            "nutrients": [
                {"name": "energy_kcal", "value": 52.0, "unit": "kcal"},
                {"name": "carbohydrate_g", "value": 11.4, "unit": "g"},
                {"name": "sugars_g", "value": 10.4, "unit": "g"},
                {"name": "fibre_g", "value": 2.4, "unit": "g"},
            ],
        },
    ]

    foods: list[Food] = []

    for food_data in foods_data:
        food = Food(
            name=food_data["name"],
            category=food_data["category"],
        )
        db_session.add(food)
        await db_session.flush()

        for nutrient_data in food_data["nutrients"]:
            nutrient = Nutrient(
                food_id=food.id,
                nutrient_name=nutrient_data["name"],
                value_per_100g=nutrient_data["value"],
                unit=nutrient_data["unit"],
            )
            db_session.add(nutrient)

        foods.append(food)

    await db_session.commit()

    for food in foods:
        await db_session.refresh(food)

    return foods

