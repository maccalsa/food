"""Nutrient model."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base

if TYPE_CHECKING:
    from app.models.food import Food


class Nutrient(Base):
    """Nutrient model representing nutritional values per 100g."""

    __tablename__ = "nutrients"

    id: Mapped[int] = mapped_column(primary_key=True)
    food_id: Mapped[int] = mapped_column(
        ForeignKey("foods.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nutrient_name: Mapped[str] = mapped_column(String(100), nullable=False)
    value_per_100g: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="g")

    # Relationships
    food: Mapped["Food"] = relationship("Food", back_populates="nutrients")

    # Indexes
    __table_args__ = (
        Index("idx_nutrients_food_id", "food_id"),
        Index("idx_nutrients_name", "nutrient_name"),
        Index("idx_nutrients_food_name", "food_id", "nutrient_name", unique=True),
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Nutrient(id={self.id}, food_id={self.food_id}, "
            f"name='{self.nutrient_name}', value={self.value_per_100g} {self.unit})>"
        )

