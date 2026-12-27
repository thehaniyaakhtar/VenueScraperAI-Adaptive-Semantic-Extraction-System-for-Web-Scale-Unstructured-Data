from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Venue(BaseModel):
    """One venue. The descriptions are sent to the language model."""

    model_config = ConfigDict(coerce_numbers_to_str=True)

    name: str = Field(description="Venue or hotel name, exactly as written")
    hall: str = Field("", description="Name of the hall inside the venue, if shown")
    location: str = Field("", description="Area and city, as written")
    price: str = Field("", description="Price as written, e.g. 'Rs. 850 per plate'")
    capacity: str = Field("", description="Guests as written, e.g. '150-1200'")
    rating: Optional[float] = Field(None, description="Star rating out of 5")
    reviews: Optional[int] = Field(None, description="Number of reviews")
    description: str = Field("", description="One short sentence from the listing")

    @field_validator("name", "hall", "location", "price", "capacity", "description", mode="before")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return ""
        return " ".join(value.split()) if isinstance(value, str) else value

    @field_validator("rating", "reviews", mode="before")
    @classmethod
    def clean_number(cls, value):
        """Turn '1,200' or '' into something usable instead of losing the venue."""
        if isinstance(value, str):
            value = value.replace(",", "").strip()
            try:
                value = float(value)
            except ValueError:
                return None
        return value

    @field_validator("rating")
    @classmethod
    def rating_in_range(cls, value):
        return value if value is not None and 0 <= value <= 5 else None
