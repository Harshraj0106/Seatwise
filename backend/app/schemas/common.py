from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer


class StrictIn(BaseModel):
    """Base for request bodies: unknown fields are an error, never silently dropped.

    That is what stops a client from sneaking in fields like "role" on register.
    """

    model_config = ConfigDict(extra="forbid")


# Money always leaves the API as a 2-decimal string ("1499.00"): strings keep it exact in JSON,
# where a number would be read as a float by most clients.
Price = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]
