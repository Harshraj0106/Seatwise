from pydantic import BaseModel, ConfigDict


class StrictIn(BaseModel):
    """Base for request bodies: unknown fields are an error, never silently dropped.

    That is what stops a client from sneaking in fields like "role" on register.
    """

    model_config = ConfigDict(extra="forbid")
