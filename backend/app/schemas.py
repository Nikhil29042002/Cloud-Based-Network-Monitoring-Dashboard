from ipaddress import IPv4Address, IPv4Network
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Device(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}$")
    ip: IPv4Address
    mac: str = Field(pattern=r"^([a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}$")
    type: str = Field(min_length=1, max_length=50)
    location: str = Field(min_length=1, max_length=64)
    manufacturer: str = Field(min_length=1, max_length=64)

    @field_validator("ip")
    @classmethod
    def private(cls, v):
        if not any(
            v in IPv4Network(n)
            for n in ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
        ):
            raise ValueError("Use a private IPv4 address")
        return v


class Rule(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    metric: Literal["latency", "bandwidth", "loss", "cpu", "memory", "offline"]
    warning: float = Field(ge=0)
    critical: float = Field(gt=0, le=10000)
    enabled: bool = True

    @model_validator(mode="after")
    def bounds(self):
        if (
            self.warning >= self.critical
            or (self.metric != "latency" and self.critical > 100)
            or (self.metric == "offline" and self.critical >= 1)
        ):
            raise ValueError("Invalid thresholds")
        return self
