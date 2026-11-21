from decimal import Decimal
from typing import Annotated

from pydantic import Field


VATRate = Annotated[Decimal, Field(ge=0, le=100, decimal_places=3)]
