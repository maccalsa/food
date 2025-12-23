"""Integration tests for API endpoints."""

import pytest


@pytest.mark.asyncio
class TestHealthEndpoint:
    """Tests for health check endpoint."""

    async def test_health_check(self, client) -> None:
        """Test health check endpoint."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data

    async def test_root_endpoint(self, client) -> None:
        """Test root endpoint."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data


@pytest.mark.asyncio
class TestMealCalculationEndpoint:
    """Tests for meal calculation endpoint."""

    async def test_calculate_meal_success(
        self,
        client,
        sample_food,
    ) -> None:
        """Test successful meal calculation."""
        payload = {
            "ingredients": [
                {"name": "Broccoli, raw", "amount": 150, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert "total_nutrition" in data
        assert "ingredients" in data
        assert "diabetes_summary" in data

        assert len(data["ingredients"]) == 1
        assert data["ingredients"][0]["name"] == "Broccoli, raw"
        assert data["ingredients"][0]["amount_g"] == 150.0

    async def test_calculate_meal_multiple_ingredients(
        self,
        client,
        sample_foods,
    ) -> None:
        """Test meal calculation with multiple ingredients."""
        payload = {
            "ingredients": [
                {"name": "Chicken breast, raw", "amount": 200, "unit": "g"},
                {"name": "Apple, raw", "amount": 100, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert len(data["ingredients"]) == 2
        assert "total_nutrition" in data

    async def test_calculate_meal_food_not_found(self, client) -> None:
        """Test meal calculation with non-existent food."""
        payload = {
            "ingredients": [
                {"name": "Non-existent food", "amount": 100, "unit": "g"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 400
        assert "Food not found" in response.json()["detail"]

    async def test_calculate_meal_invalid_unit(self, client, sample_food) -> None:
        """Test meal calculation with invalid unit."""
        payload = {
            "ingredients": [
                {"name": "Broccoli, raw", "amount": 100, "unit": "invalid"},
            ],
        }

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 422  # Validation error

    async def test_calculate_meal_empty_ingredients(self, client) -> None:
        """Test meal calculation with empty ingredients."""
        payload = {"ingredients": []}

        response = await client.post("/api/v1/meals/calculate", json=payload)
        assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
class TestFoodSearchEndpoint:
    """Tests for food search endpoint."""

    async def test_search_foods_success(self, client, sample_food) -> None:
        """Test successful food search."""
        response = await client.get("/api/v1/foods/search?q=broccoli")
        assert response.status_code == 200

        data = response.json()
        assert "foods" in data
        assert "count" in data
        assert "query" in data
        assert data["query"] == "broccoli"
        assert len(data["foods"]) > 0

    async def test_search_foods_no_results(self, client) -> None:
        """Test food search with no results."""
        response = await client.get("/api/v1/foods/search?q=xyz123nonexistent")
        assert response.status_code == 200

        data = response.json()
        assert data["count"] == 0
        assert len(data["foods"]) == 0

    async def test_search_foods_limit(self, client, sample_foods) -> None:
        """Test food search with limit."""
        response = await client.get("/api/v1/foods/search?q=raw&limit=1")
        assert response.status_code == 200

        data = response.json()
        assert len(data["foods"]) <= 1

    async def test_get_food_by_id_success(self, client, sample_food) -> None:
        """Test getting food by ID."""
        response = await client.get(f"/api/v1/foods/{sample_food.id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == sample_food.id
        assert data["name"] == sample_food.name
        assert "nutrients" in data

    async def test_get_food_by_id_not_found(self, client) -> None:
        """Test getting non-existent food by ID."""
        response = await client.get("/api/v1/foods/99999")
        assert response.status_code == 404

