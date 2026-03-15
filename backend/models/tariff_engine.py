"""Tariff simulation engine with multiple scenarios"""
import statistics
from typing import List, Dict, Tuple
from backend.models.household import Household
from backend.models.equity_model import EquityModel

class TariffEngine:
    """Simulates different tariff structures and calculates impacts"""
    
    # Base tariff rates (KES per kWh) - realistic Kenya rates
    BASE_RATE = 18.0  # Current average
    
    def __init__(self):
        self.equity_model = EquityModel()
    
    def calculate_consumption_only_tariff(self, household: Household) -> Dict:
        """Current model: Simple consumption-based tariff"""
        monthly_bill = household.monthly_consumption_kwh * self.BASE_RATE
        return {
            'tariff_name': 'Consumption-Only (Current)',
            'monthly_bill': round(monthly_bill, 2),
            'rate_per_kwh': self.BASE_RATE,
            'subsidy': 0,
        }
    
    def calculate_progressive_tariff(self, household: Household) -> Dict:
        """Progressive tiered tariff - higher consumption = higher rates"""
        consumption = household.monthly_consumption_kwh
        
        # Tier 1: 0-50 kWh @ 15 KES
        # Tier 2: 50-150 kWh @ 18 KES
        # Tier 3: 150+ kWh @ 22 KES
        
        if consumption <= 50:
            bill = consumption * 15
            avg_rate = 15
        elif consumption <= 150:
            bill = (50 * 15) + ((consumption - 50) * 18)
            avg_rate = bill / consumption
        else:
            bill = (50 * 15) + (100 * 18) + ((consumption - 150) * 22)
            avg_rate = bill / consumption
        
        return {
            'tariff_name': 'Progressive Tiered',
            'monthly_bill': round(bill, 2),
            'rate_per_kwh': round(avg_rate, 2),
            'subsidy': 0,
        }
    
    def calculate_lifeline_tariff(self, household: Household) -> Dict:
        """Lifeline tariff: Subsidized baseline + market rates above"""
        consumption = household.monthly_consumption_kwh
        lifeline_threshold = 50  # kWh
        lifeline_rate = 12  # KES per kWh (subsidized)
        market_rate = 20  # KES per kWh
        
        if consumption <= lifeline_threshold:
            bill = consumption * lifeline_rate
            subsidy = consumption * (self.BASE_RATE - lifeline_rate)
        else:
            bill = (lifeline_threshold * lifeline_rate) + ((consumption - lifeline_threshold) * market_rate)
            subsidy = lifeline_threshold * (self.BASE_RATE - lifeline_rate)
        
        return {
            'tariff_name': 'Lifeline + Market',
            'monthly_bill': round(bill, 2),
            'rate_per_kwh': round(bill / consumption, 2),
            'subsidy': round(subsidy, 2),
        }
    
    def calculate_equity_adjusted_tariff(self, household: Household) -> Dict:
        """
        Our innovation: Multi-factor equity-adjusted tariff
        Combines consumption with equity factors for targeted subsidies
        """
        consumption = household.monthly_consumption_kwh
        
        # Get equity classification
        classification = self.equity_model.classify_household(household, self.BASE_RATE)
        
        # Base progressive rate
        if consumption <= 50:
            base_bill = consumption * 15
        elif consumption <= 150:
            base_bill = (50 * 15) + ((consumption - 50) * 18)
        else:
            base_bill = (50 * 15) + (100 * 18) + ((consumption - 150) * 22)
        
        # Apply equity-based subsidy
        subsidy = 0
        if classification['category'] == 'Highly Vulnerable':
            subsidy = base_bill * 0.40  # 40% subsidy
        elif classification['category'] == 'Vulnerable':
            subsidy = base_bill * 0.20  # 20% subsidy
        
        final_bill = base_bill - subsidy
        
        return {
            'tariff_name': 'Equity-Adjusted (Multi-Factor)',
            'monthly_bill': round(final_bill, 2),
            'rate_per_kwh': round(final_bill / consumption, 2),
            'subsidy': round(subsidy, 2),
            'equity_category': classification['category'],
            'vulnerability_score': classification['vulnerability_score'],
        }
    
    def calculate_hybrid_smart_tariff(self, household: Household) -> Dict:
        """
        Hybrid smart tariff: Combines all factors with AI optimization
        - Lifeline for baseline consumption
        - Progressive for discretionary
        - Equity adjustments for vulnerable
        """
        consumption = household.monthly_consumption_kwh
        classification = self.equity_model.classify_household(household, self.BASE_RATE)
        
        # Estimate baseline (essential) vs discretionary
        baseline_consumption = min(consumption, 40 + (household.household_size * 5))
        discretionary = max(0, consumption - baseline_consumption)
        
        # Baseline: heavily subsidized
        baseline_bill = baseline_consumption * 10
        
        # Discretionary: market rate
        discretionary_bill = discretionary * 20
        
        base_bill = baseline_bill + discretionary_bill
        
        # Equity adjustment
        subsidy = 0
        if classification['category'] == 'Highly Vulnerable':
            subsidy = base_bill * 0.35
        elif classification['category'] == 'Vulnerable':
            subsidy = base_bill * 0.15
        
        final_bill = base_bill - subsidy
        
        return {
            'tariff_name': 'Hybrid Smart (AI-Optimized)',
            'monthly_bill': round(final_bill, 2),
            'rate_per_kwh': round(final_bill / consumption, 2),
            'subsidy': round(subsidy, 2),
            'equity_category': classification['category'],
            'baseline_consumption': round(baseline_consumption, 2),
            'discretionary_consumption': round(discretionary, 2),
        }
    
    def simulate_all_tariffs(self, household: Household) -> Dict:
        """Simulate all tariff scenarios for a single household"""
        return {
            'household_id': household.id,
            'consumption_kwh': household.monthly_consumption_kwh,
            'household_size': household.household_size,
            'region': household.region,
            'tariffs': {
                'consumption_only': self.calculate_consumption_only_tariff(household),
                'progressive': self.calculate_progressive_tariff(household),
                'lifeline': self.calculate_lifeline_tariff(household),
                'equity_adjusted': self.calculate_equity_adjusted_tariff(household),
                'hybrid_smart': self.calculate_hybrid_smart_tariff(household),
            }
        }
    
    def simulate_population(self, households: List[Household]) -> Dict:
        """Simulate all tariffs for entire population and calculate aggregate metrics"""
        simulations = [self.simulate_all_tariffs(h) for h in households]
        
        # Calculate aggregate metrics for each tariff
        tariff_names = ['consumption_only', 'progressive', 'lifeline', 'equity_adjusted', 'hybrid_smart']
        aggregate_metrics = {}
        
        for tariff_name in tariff_names:
            bills = [s['tariffs'][tariff_name]['monthly_bill'] for s in simulations]
            subsidies = [s['tariffs'][tariff_name].get('subsidy', 0) for s in simulations]
            
            aggregate_metrics[tariff_name] = {
                'tariff_name': simulations[0]['tariffs'][tariff_name]['tariff_name'],
                'avg_monthly_bill': round(sum(bills) / len(bills), 2),
                'median_monthly_bill': round(statistics.median(bills), 2),
                'total_monthly_subsidy': round(sum(subsidies), 2),
                'subsidy_per_household': round(sum(subsidies) / len(subsidies), 2),
                'bill_std_dev': round(statistics.stdev(bills) if len(bills) > 1 else 0, 2),
                'gini_coefficient': round(self._calculate_gini(bills), 3),
            }
        
        return {
            'total_households': len(households),
            'simulations': simulations,
            'aggregate_metrics': aggregate_metrics,
        }
    
    @staticmethod
    def _calculate_gini(values: List[float]) -> float:
        """Calculate Gini coefficient (0=perfect equality, 1=perfect inequality)"""
        sorted_values = sorted(values)
        n = len(values)
        cumsum = sum(sorted_values[i] * (i + 1) for i in range(n))
        total = sum(sorted_values)
        if total == 0:
            return 0
        gini = (2 * cumsum) / (n * total) - (n + 1) / n
        return max(0, gini)
