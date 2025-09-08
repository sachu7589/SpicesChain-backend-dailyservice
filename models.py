from pydantic import BaseModel, Field, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from datetime import datetime
from typing import Optional, Any
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(
        cls, _source_type: Any, _handler: Any
    ) -> Any:
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(cls.validate)

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(
        cls, _core_schema: Any, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return {"type": "string"}

class SpicePriceBase(BaseModel):
    spice_name: str = Field(..., description="Name of the spice")
    min_amount: float = Field(..., description="Minimum price amount")
    max_amount: float = Field(..., description="Maximum price amount")
    avg_amount: float = Field(..., description="Average price amount")
    date_time: str = Field(..., description="Date and time of the price")
    total_records: int = Field(..., description="Total number of records processed")

class SpicePriceCreate(SpicePriceBase):
    pass

class SpicePrice(SpicePriceBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }
