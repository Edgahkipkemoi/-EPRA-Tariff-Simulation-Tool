"""Flask backend for EPRA Tariff Simulation Tool"""
from flask import Flask, jsonify, request
from flask_cors import CORS
import json
from backend.data.synthetic_data import SyntheticDataGenerator
from backend.models.tariff_engine import TariffEngine
from backend.models.equity_model import EquityModel

app = Flask(__name__)
CORS(app)

# Initialize
data_generator = SyntheticDataGenerator()
tariff_engine = TariffEngine()
equity_model = EquityModel()

# Cache for generated data
_households_cache = None
_simulation_cache = None

def get_households():
    """Get or generate households"""
    global _households_cache
    if _households_cache is None:
        _households_cache = data_generator.generate_households(1000)
    return _households_cache

def get_simulation():
    """Get or generate simulation"""
    global _simulation_cache
    if _simulation_cache is None:
        households = get_households()
        _simulation_cache = tariff_engine.simulate_population(households)
    return _simulation_cache

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok', 'message': 'EPRA Tariff Simulation Tool API'})

@app.route('/api/households', methods=['GET'])
def households():
    """Get all households"""
    hh = get_households()
    return jsonify({
        'total': len(hh),
        'households': [h.to_dict() for h in hh[:100]]  # Return first 100
    })

@app.route('/api/simulation', methods=['GET'])
def simulation():
    """Get full simulation results"""
    sim = get_simulation()
    return jsonify({
        'total_households': sim['total_households'],
        'aggregate_metrics': sim['aggregate_metrics'],
    })

@app.route('/api/tariff-comparison', methods=['GET'])
def tariff_comparison():
    """Get tariff comparison metrics"""
    sim = get_simulation()
    
    comparison = {}
    for tariff_key, metrics in sim['aggregate_metrics'].items():
        comparison[tariff_key] = {
            'name': metrics['tariff_name'],
            'avg_bill': metrics['avg_monthly_bill'],
            'median_bill': metrics['median_monthly_bill'],
            'total_subsidy': metrics['total_monthly_subsidy'],
            'subsidy_per_hh': metrics['subsidy_per_household'],
            'inequality_gini': metrics['gini_coefficient'],
            'bill_std_dev': metrics['bill_std_dev'],
        }
    
    return jsonify(comparison)

@app.route('/api/equity-analysis', methods=['GET'])
def equity_analysis():
    """Get equity analysis for current tariff"""
    households = get_households()
    classification = equity_model.classify_population(households, tariff_engine.BASE_RATE)
    
    return jsonify({
        'total_households': classification['total_households'],
        'vulnerable_households': classification['vulnerable_households'],
        'highly_vulnerable_households': classification['highly_vulnerable_households'],
        'vulnerability_rate': classification['vulnerability_rate'],
        'highly_vulnerable_rate': classification['highly_vulnerable_rate'],
        'avg_vulnerability_score': classification['avg_vulnerability_score'],
        'avg_affordability_stress': classification['avg_affordability_stress'],
    })

@app.route('/api/household/<household_id>', methods=['GET'])
def get_household_detail(household_id):
    """Get detailed analysis for a specific household"""
    households = get_households()
    household = next((h for h in households if h.id == household_id), None)
    
    if not household:
        return jsonify({'error': 'Household not found'}), 404
    
    # Get all tariff simulations
    tariff_results = tariff_engine.simulate_all_tariffs(household)
    
    # Get equity classification
    equity_class = equity_model.classify_household(household, tariff_engine.BASE_RATE)
    
    return jsonify({
        'household': household.to_dict(),
        'equity_classification': equity_class,
        'tariff_simulations': tariff_results['tariffs'],
    })

@app.route('/api/insights', methods=['GET'])
def insights():
    """Generate regulatory insights"""
    sim = get_simulation()
    households = get_households()
    
    # Calculate key insights
    consumption_only = sim['aggregate_metrics']['consumption_only']
    equity_adjusted = sim['aggregate_metrics']['equity_adjusted']
    hybrid_smart = sim['aggregate_metrics']['hybrid_smart']
    
    # Equity classification
    equity_class = equity_model.classify_population(households, tariff_engine.BASE_RATE)
    
    insights_data = {
        'current_state': {
            'avg_bill': consumption_only['avg_monthly_bill'],
            'inequality_gini': consumption_only['gini_coefficient'],
            'vulnerable_rate': equity_class['vulnerability_rate'],
        },
        'equity_adjusted_impact': {
            'bill_change': round(equity_adjusted['avg_monthly_bill'] - consumption_only['avg_monthly_bill'], 2),
            'subsidy_cost': equity_adjusted['total_monthly_subsidy'],
            'inequality_improvement': round(consumption_only['gini_coefficient'] - equity_adjusted['gini_coefficient'], 3),
        },
        'hybrid_smart_impact': {
            'bill_change': round(hybrid_smart['avg_monthly_bill'] - consumption_only['avg_monthly_bill'], 2),
            'subsidy_cost': hybrid_smart['total_monthly_subsidy'],
            'inequality_improvement': round(consumption_only['gini_coefficient'] - hybrid_smart['gini_coefficient'], 3),
        },
        'recommendations': [
            'Implement multi-factor equity model to reduce misclassification of vulnerable households',
            'Use hybrid smart tariff to balance affordability with cost recovery',
            'Target subsidies to highly vulnerable households (40% of bill)',
            'Monitor affordability stress and adjust tariffs quarterly',
            'Integrate geographic and household size data into tariff design',
        ]
    }
    
    return jsonify(insights_data)

@app.route('/api/export-report', methods=['GET'])
def export_report():
    """Export comprehensive analysis report"""
    sim = get_simulation()
    households = get_households()
    equity_class = equity_model.classify_population(households, tariff_engine.BASE_RATE)
    
    report = {
        'title': 'EPRA Tariff Simulation Analysis Report',
        'date': '2026-03-15',
        'executive_summary': {
            'total_households_analyzed': len(households),
            'vulnerable_households': equity_class['vulnerable_households'],
            'highly_vulnerable_households': equity_class['highly_vulnerable_households'],
        },
        'tariff_scenarios': sim['aggregate_metrics'],
        'equity_metrics': {
            'vulnerability_rate': equity_class['vulnerability_rate'],
            'highly_vulnerable_rate': equity_class['highly_vulnerable_rate'],
            'avg_vulnerability_score': equity_class['avg_vulnerability_score'],
        },
        'recommendations': [
            'Adopt multi-factor equity model for tariff classification',
            'Implement progressive tiered tariffs with equity adjustments',
            'Establish lifeline tariff for baseline consumption',
            'Use AI-optimized hybrid tariff for cost recovery and equity',
            'Regular monitoring and adjustment of tariff parameters',
        ]
    }
    
    return jsonify(report)

if __name__ == '__main__':
    print("Starting EPRA Tariff Simulation Tool API...")
    print("Available endpoints:")
    print("  GET /api/health")
    print("  GET /api/households")
    print("  GET /api/simulation")
    print("  GET /api/tariff-comparison")
    print("  GET /api/equity-analysis")
    print("  GET /api/household/<id>")
    print("  GET /api/insights")
    print("  GET /api/export-report")
    app.run(debug=True, port=5000)
