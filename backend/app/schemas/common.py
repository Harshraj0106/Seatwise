from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictInt


class StrictIn(BaseModel):
    """Base for request bodies: unknown fields are an error, never silently dropped.

    That is what stops a client from sneaking in fields like "role" on register.
    """

    model_config = ConfigDict(extra="forbid")


# Money always leaves the API as a 2-decimal string ("1499.00"): strings keep it exact in JSON,
# where a number would be read as a float by most clients.
Price = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]


# A positive whole number of tickets or seats. Strict: "2", 1.5 and true are rejected.
# The cap matches the per-event seat cap and keeps absurd values from overflowing the DB integer.
Count = Annotated[StrictInt, Field(ge=1, le=100_000)]
