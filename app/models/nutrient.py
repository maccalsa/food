"""Nutrient model."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Index, Numeric, String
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
    nutrient_acronym: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        comment="Original CoFID acronym (e.g., KCALS, PROT, FAT)",
    )
    value_per_100g: Mapped[float | None] = mapped_column(
        Numeric(10, 3),
        nullable=True,
        comment="Numeric value per 100g. Null if is_trace or is_not_determined is True",
    )
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="g")
    is_trace: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="True if value is 'Tr' (trace amount present)",
    )
    is_not_determined: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="True if value is 'N' (present but amount not determined)",
    )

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
        if self.is_trace:
            value_str = "Tr"
        elif self.is_not_determined:
            value_str = "N"
        else:
            value_str = f"{self.value_per_100g} {self.unit}"
        return (
            f"<Nutrient(id={self.id}, food_id={self.food_id}, "
            f"name='{self.nutrient_name}', value={value_str})>"
        )

