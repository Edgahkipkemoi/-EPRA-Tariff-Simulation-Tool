"""Household data model and utilities"""
from dataclasses import dataclass
from typing import List

@dataclass
class Household:
    """Represents a household with energy consumption and socio-economic data"""
    id: str
    region: str  # Nairobi, Mombasa, Kisumu, Rural, etc.
    dwelling_type: str  # Apartment, House, Informal
    household_size: int
    monthly_consumption_kwh: float
    income_level: str  # Low, Middle, High
    has_elderly: bool
    has_children: bool
    employment_status: str  # Employed, Self-employed, Unemployed
    
    def to_dict(self):
        return {
            'id': self.id,
            'region': self.region,
            'dwelling_type': self.dwelling_type,
            'household_size': self.household_size,
            'monthly_consumption_kwh': self.monthly_consumption_kwh,
            'income_level': self.income_level,
            'has_elderly': self.has_elderly,
            'has_children': self.has_children,
            'employment_status': self.employment_status,
        }
