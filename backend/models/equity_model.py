"""Multi-factor equity classification model"""
import statistics
from typing import List, Dict, Tuple
from backend.models.household import Household

class EquityModel:
    """
    Multi-factor equity model that classifies households based on:
    - Income proxy (dwelling type, region)
    - Household size (affordability per capita)
    - Vulnerability indicators (elderly, children, employment)
    - Geographic development level
    """
    
    # Regional development index (proxy for infrastructure & income)
    REGION_DEVELOPMENT = {
        'Nairobi': 0.8,
        'Mombasa': 0.6,
        'Kisumu': 0.4,
        'Nakuru': 0.5,
        'Rural': 0.2,
    }
    
    # Dwelling type income proxy
    DWELLING_INCOME_PROXY = {
        'Apartment': 0.7,
        'House': 0.6,
        'Informal': 0.2,
    }
    
    def __init__(self):
        self.vulnerability_threshold = 0.6
        self.affordability_threshold = 0.5
    
    def calculate_income_proxy(self, household: Household) -> float:
        """Calculate income proxy (0-1 scale, higher = more affluent)"""
        dwelling_score = self.DWELLING_INCOME_PROXY.get(household.dwelling_type, 0.5)
        region_score = self.REGION_DEVELOPMENT.get(household.region, 0.4)
        
        # Weighted average
        income_proxy = (dwelling_score * 0.6 + region_score * 0.4)
        return income_proxy
    
    def calculate_vulnerability_score(self, household: Household) -> float:
        """Calculate vulnerability (0-1 scale, higher = more vulnerable)"""
        vulnerability = 0.0
        
        # Unemployment is high vulnerability
        if household.employment_status == 'Unemployed':
            vulnerability += 0.4
        elif household.employment_status == 'Self-employed':
            vulnerability += 0.2
        
        # Presence of dependents increases vulnerability
        if household.has_elderly:
            vulnerability += 0.2
        if household.has_children:
            vulnerability += 0.15
        
        # Low income proxy
        income_proxy = self.calculate_income_proxy(household)
        if income_proxy < 0.4:
            vulnerability += 0.25
        
        return min(vulnerability, 1.0)
    
    def calculate_affordability_stress(self, household: Household, tariff_rate: float) -> float:
        """
        Calculate affordability stress (0-1 scale, higher = more stressed)
        Based on: monthly bill / estimated income
        """
        monthly_bill = household.monthly_consumption_kwh * tariff_rate
        
        # Estimate monthly income from proxy (very rough)
        income_proxy = self.calculate_income_proxy(household)
        estimated_monthly_income = 15000 + (income_proxy * 85000)  # KES 15k-100k range
        
        # Affordability ratio (bill as % of income)
        affordability_ratio = monthly_bill / estimated_monthly_income
        
        # Normalize to 0-1 (stress increases above 5% of income)
        stress = min(affordability_ratio / 0.05, 1.0)
        return stress
    
    def classify_household(self, household: Household, tariff_rate: float) -> Dict:
        """
        Classify household into vulnerability category
        Returns: {category, vulnerability_score, affordability_stress, needs_subsidy}
        """
        vulnerability = self.calculate_vulnerability_score(household)
        affordability_stress = self.calculate_affordability_stress(household, tariff_rate)
        
        # Combined equity score
        equity_score = (vulnerability * 0.6 + affordability_stress * 0.4)
        
        # Classification
        if equity_score >= self.vulnerability_threshold:
            category = 'Highly Vulnerable'
            needs_subsidy = True
        elif equity_score >= self.affordability_threshold:
            category = 'Vulnerable'
            needs_subsidy = True
        else:
            category = 'Non-Vulnerable'
            needs_subsidy = False
        
        return {
            'category': category,
            'vulnerability_score': round(vulnerability, 3),
            'affordability_stress': round(affordability_stress, 3),
            'equity_score': round(equity_score, 3),
            'needs_subsidy': needs_subsidy,
        }
    
    def classify_population(self, households: List[Household], tariff_rate: float) -> Dict:
        """Classify entire population and return statistics"""
        classifications = [self.classify_household(h, tariff_rate) for h in households]
        
        vulnerable_count = sum(1 for c in classifications if c['needs_subsidy'])
        highly_vulnerable_count = sum(1 for c in classifications if c['category'] == 'Highly Vulnerable')
        
        return {
            'total_households': len(households),
            'vulnerable_households': vulnerable_count,
            'highly_vulnerable_households': highly_vulnerable_count,
            'vulnerability_rate': round(vulnerable_count / len(households), 3),
            'highly_vulnerable_rate': round(highly_vulnerable_count / len(households), 3),
            'avg_vulnerability_score': round(statistics.mean([c['vulnerability_score'] for c in classifications]), 3),
            'avg_affordability_stress': round(statistics.mean([c['affordability_stress'] for c in classifications]), 3),
            'classifications': classifications,
        }
