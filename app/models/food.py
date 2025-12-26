"""Food model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base

if TYPE_CHECKING:
    from app.models.nutrient import Nutrient


class Food(Base):
    """Food model representing a food item from COFID dataset."""

    __tablename__ = "foods"

    id: Mapped[int] = mapped_column(primary_key=True)
    food_code: Mapped[int] = mapped_column(
        nullable=False,
        unique=True,
        index=True,
        comment="CoFID food code (up to 6 digits, unique identifier)",
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    group: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
        index=True,
        comment="Food sub-group code (e.g., AA, BA, DG)",
    )
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_codes: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Comma-separated previous food codes from earlier editions",
    )
    main_data_reference: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Principal report(s) or publication(s) source for this food",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    nutrients: Mapped[list["Nutrient"]] = relationship(
        "Nutrient",
        back_populates="food",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Indexes
    __table_args__ = (
        Index("idx_foods_name", "name"),
        Index("idx_foods_category", "category"),
        Index("idx_foods_food_code", "food_code"),
        Index("idx_foods_group", "group"),
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Food(id={self.id}, food_code={self.food_code}, name='{self.name}')>"

