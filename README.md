# COFID Nutrition API

A production-ready, fully asynchronous RESTful Python API for calculating nutritional values from ingredients using the UK COFID (McCance & Widdowson) dataset. Designed to help applications break down nutritional values of recipes and aid people with dietary problems such as diabetes.

## Features

- **Fully Asynchronous**: Built with FastAPI and async SQLAlchemy for high performance
- **UK COFID Dataset**: Uses the official UK food composition database
- **Accurate Calculations**: Per-100g scaling with precise unit conversions
- **Fuzzy Food Matching**: Intelligent food name matching using rapidfuzz
- **Diabetes Support**: Specialized nutrition summaries (total carbs, fibre, net carbs)
- **Type Safe**: Full type hints with mypy strict mode
- **Well Tested**: Comprehensive test suite with 90%+ coverage
- **Docker Ready**: Complete Docker and docker-compose setup
- **Code Quality**: Pre-commit hooks, black, ruff, mypy

## Technology Stack

- **Framework**: FastAPI (async-first)
- **Database**: SQLite (dev) / PostgreSQL (production)
- **ORM**: SQLAlchemy 2.0 (async)
- **Package Manager**: Poetry
- **Testing**: pytest with pytest-asyncio
- **Code Quality**: mypy, black, ruff, pre-commit hooks
- **Containerization**: Docker + docker-compose

## Quick Start

### Prerequisites

- Python 3.11+
- Poetry
- Docker and docker-compose (optional, for containerized deployment)

### Installation

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Install dependencies using Poetry**:
   ```bash
   make install
   ```

3. **Initialize the database**:
   ```bash
   make db-init
   ```

4. **Extract COFID data** (ensure the Excel file is in the project root):
   ```bash
   make extract-data
   ```

5. **Run the development server**:
   ```bash
   make run
   ```

The API will be available at `http://localhost:8000`

### Docker Setup

1. **Build and start services**:
   ```bash
   make docker-build
   make docker-up
   ```

2. **View logs**:
   ```bash
   make docker-logs
   ```

3. **Stop services**:
   ```bash
   make docker-down
   ```

## API Documentation

Once the server is running, interactive API documentation is available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Health Check

```http
GET /health
```

Returns API health status.

### Calculate Meal Nutrition

```http
POST /api/v1/meals/calculate
Content-Type: application/json

{
  "ingredients": [
    {"name": "broccoli", "amount": 150, "unit": "g"},
    {"name": "chicken breast", "amount": 200, "unit": "g"},
    {"name": "olive oil", "amount": 15, "unit": "ml"}
  ]
}
```

**Response**:
```json
{
  "total_nutrition": {
    "energy_kcal": 450.5,
    "carbohydrate_g": 12.3,
    "sugars_g": 2.1,
    "fibre_g": 5.2,
    "fat_g": 18.7,
    "protein_g": 65.2,
    "salt_g": 0.8
  },
  "ingredients": [
    {
      "name": "broccoli",
      "amount_g": 150.0,
      "amount": 150.0,
      "unit": "g",
      "nutrition": { ... }
    }
  ],
  "diabetes_summary": {
    "total_carbs_g": 12.3,
    "fibre_g": 5.2,
    "net_carbs_g": 7.1
  }
}
```

### Search Foods

```http
GET /api/v1/foods/search?q=broccoli&limit=10&min_score=60
```

Search for foods using fuzzy matching.

### Get Food by ID

```http
GET /api/v1/foods/{food_id}
```

Get detailed information about a specific food.

## Supported Units

- **Weight**: `g`, `kg`, `oz`, `lb`
- **Volume**: `ml`, `l`, `cup`, `tbsp`, `tsp`

Volume-to-weight conversions use a density table for common ingredients (water, milk, oils, etc.).

## Development

### Setup Development Environment

1. **Install pre-commit hooks**:
   ```bash
   make install-pre-commit
   ```

2. **Run code quality checks**:
   ```bash
   make check-all  # Runs lint, type-check, format-check, and tests
   ```

### Available Make Commands

- `make install` - Install dependencies via Poetry
- `make test` - Run tests with coverage
- `make lint` - Run linting (ruff)
- `make lint-fix` - Run ruff with auto-fix
- `make type-check` - Run mypy type checking
- `make format` - Format code with black
- `make format-check` - Check code formatting
- `make clean` - Clean cache files
- `make docker-build` - Build Docker image
- `make docker-up` - Start services
- `make docker-down` - Stop services
- `make extract-data` - Run data extraction script
- `make run` - Run development server
- `make db-init` - Initialize database

### Running Tests

```bash
# Run all tests
make test

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/test_utils.py

# Run with verbose output
pytest -v
```

### Code Quality

The project uses several tools to ensure code quality:

- **mypy**: Static type checking (strict mode)
- **black**: Code formatting
- **ruff**: Fast linting (replaces flake8 + isort)
- **pre-commit**: Git hooks for quality checks

Run all checks:
```bash
make check-all
```

### Project Structure

```
food-api/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings management
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic schemas
│   ├── api/                 # API routes
│   ├── services/            # Business logic
│   └── utils/               # Utility functions
├── scripts/                 # Data extraction scripts
├── tests/                   # Test suite
├── docker/                  # Docker configuration
├── Makefile                 # Development tasks
├── pyproject.toml            # Poetry configuration
└── README.md                # This file
```

## Data Extraction

The COFID dataset is extracted from the Excel file using the `scripts/extract_cofid_data.py` script. This script:

- Reads the Excel file asynchronously
- Extracts food names and nutritional values
- Normalizes nutrient names
- Stores data in the database with proper relationships

To extract data:
```bash
make extract-data
```

## Database Schema

### Foods Table
- `id`: Primary key
- `name`: Food name (indexed)
- `category`: Food category
- `description`: Optional description
- `created_at`: Timestamp

### Nutrients Table
- `id`: Primary key
- `food_id`: Foreign key to foods
- `nutrient_name`: Name of nutrient (e.g., "energy_kcal", "carbohydrate_g")
- `value_per_100g`: Value per 100g
- `unit`: Unit of measurement (g, kcal, mg, etc.)

## Configuration

Configuration is managed through environment variables. See `.env.example` for available options.

Key settings:
- `DATABASE_URL`: Database connection string
- `DEBUG`: Enable debug mode
- `API_V1_PREFIX`: API prefix (default: `/api/v1`)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and quality checks: `make check-all`
5. Commit your changes (pre-commit hooks will run automatically)
6. Push to your branch
7. Create a pull request

## License

MIT License

## Acknowledgments

- UK Government for the COFID dataset
- McCance & Widdowson's The Composition of Foods

## Support

For issues and questions, please open an issue on the repository.

