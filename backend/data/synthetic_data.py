"""Generate realistic synthetic household data for Kenya"""
import random
from typing import List
from backend.models.household import Household

class SyntheticDataGenerator:
    """Generates realistic synthetic household data"""
    
    def __init__(self, seed=42):
        random.seed(seed)
    
    def generate_households(self, count: int = 1000) -> List[Household]:
        """Generate synthetic households with realistic distributions"""
        households = []
        
        regions = ['Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Rural']
        region_weights = [250, 150, 100, 100, 400]  # 40% rural
        
        for i in range(count):
            # Region (weighted random choice)
            region = random.choices(regions, weights=region_weights)[0]
            
            # Dwelling type (correlated with region)
            if region == 'Nairobi':
                dwelling_type = random.choices(['Apartment', 'House', 'Informal'], weights=[40, 50, 10])[0]
            elif region == 'Rural':
                dwelling_type = random.choices(['House', 'Informal'], weights=[60, 40])[0]
            else:
                dwelling_type = random.choices(['Apartment', 'House', 'Informal'], weights=[20, 50, 30])[0]
            
            # Household size (1-8 people, skewed towards smaller)
            household_size = random.choices([1, 2, 3, 4, 5, 6, 7, 8], 
                                          weights=[15, 20, 20, 18, 12, 8, 5, 2])[0]
            
            # Monthly consumption (kWh) - varies by region and dwelling
            base_consumption = {
                'Nairobi': 120,
                'Mombasa': 100,
                'Kisumu': 80,
                'Nakuru': 90,
                'Rural': 40,
            }
            
            dwelling_multiplier = {
                'Apartment': 0.8,
                'House': 1.2,
                'Informal': 0.5,
            }
            
            base = base_consumption[region]
            multiplier = dwelling_multiplier[dwelling_type]
            # Add some randomness
            consumption = base * multiplier + random.gauss(0, base * 0.2)
            consumption = max(10, consumption)  # Minimum 10 kWh
            
            # Income level (correlated with region, dwelling, consumption)
            if region == 'Nairobi' and dwelling_type == 'Apartment':
                income_level = random.choices(['Middle', 'High'], weights=[60, 40])[0]
            elif region == 'Rural' or dwelling_type == 'Informal':
                income_level = random.choices(['Low', 'Middle'], weights=[70, 30])[0]
            else:
                income_level = random.choices(['Low', 'Middle', 'High'], weights=[40, 40, 20])[0]
            
            # Vulnerability indicators
            has_elderly = random.choices([True, False], weights=[15, 85])[0]
            has_children = random.choices([True, False], weights=[50, 50])[0]
            
            # Employment status (correlated with income)
            if income_level == 'High':
                employment = random.choices(['Employed', 'Self-employed'], weights=[80, 20])[0]
            elif income_level == 'Middle':
                employment = random.choices(['Employed', 'Self-employed', 'Unemployed'], weights=[60, 30, 10])[0]
            else:
                employment = random.choices(['Employed', 'Self-employed', 'Unemployed'], weights=[40, 30, 30])[0]
            
            household = Household(
                id=f'HH_{i+1:05d}',
                region=region,
                dwelling_type=dwelling_type,
                household_size=household_size,
                monthly_consumption_kwh=round(consumption, 2),
                income_level=income_level,
                has_elderly=has_elderly,
                has_children=has_children,
                employment_status=employment,
            )
            
            households.append(household)
        
        return households
    
    @staticmethod
    def get_sample_households(count: int = 10) -> List[Household]:
        """Get a small sample for quick testing"""
        generator = SyntheticDataGenerator()
        return generator.generate_households(count)
