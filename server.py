#!/usr/bin/env python3
"""
EPRA Tariff Simulation Tool - Self-contained server
Serves both the API and the frontend from a single Python process.
No external dependencies required.
"""
import http.server
import json
import urllib.parse
import random
import statistics
import math
import os
import sys
from dataclasses import dataclass, asdict
from typing import List, Dict

# ─────────────────────────────────────────────
# DATA MODEL
# ─────────────────────────────────────────────
@dataclass
class Household:
    id: str
    region: str
    dwelling_type: str
    household_size: int
    monthly_consumption_kwh: float
    income_level: str
    has_elderly: bool
    has_children: bool
    employment_status: str

    def to_dict(self):
        return asdict(self)


# ─────────────────────────────────────────────
# SYNTHETIC DATA GENERATOR
# ─────────────────────────────────────────────
def generate_households(count=1000, seed=42):
    random.seed(seed)
    households = []
    regions = ['Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Rural']
    region_weights = [250, 150, 100, 100, 400]

    base_consumption = {'Nairobi': 120, 'Mombasa': 100, 'Kisumu': 80, 'Nakuru': 90, 'Rural': 40}
    dwelling_multiplier = {'Apartment': 0.8, 'House': 1.2, 'Informal': 0.5}

    for i in range(count):
        region = random.choices(regions, weights=region_weights)[0]

        if region == 'Nairobi':
            dwelling = random.choices(['Apartment', 'House', 'Informal'], weights=[40, 50, 10])[0]
        elif region == 'Rural':
            dwelling = random.choices(['House', 'Informal'], weights=[60, 40])[0]
        else:
            dwelling = random.choices(['Apartment', 'House', 'Informal'], weights=[20, 50, 30])[0]

        size = random.choices([1,2,3,4,5,6,7,8], weights=[15,20,20,18,12,8,5,2])[0]

        base = base_consumption[region]
        mult = dwelling_multiplier[dwelling]
        consumption = max(10.0, base * mult + random.gauss(0, base * 0.2))

        if region == 'Nairobi' and dwelling == 'Apartment':
            income = random.choices(['Middle', 'High'], weights=[60, 40])[0]
        elif region == 'Rural' or dwelling == 'Informal':
            income = random.choices(['Low', 'Middle'], weights=[70, 30])[0]
        else:
            income = random.choices(['Low', 'Middle', 'High'], weights=[40, 40, 20])[0]

        has_elderly = random.choices([True, False], weights=[15, 85])[0]
        has_children = random.choices([True, False], weights=[50, 50])[0]

        if income == 'High':
            employment = random.choices(['Employed', 'Self-employed'], weights=[80, 20])[0]
        elif income == 'Middle':
            employment = random.choices(['Employed', 'Self-employed', 'Unemployed'], weights=[60, 30, 10])[0]
        else:
            employment = random.choices(['Employed', 'Self-employed', 'Unemployed'], weights=[40, 30, 30])[0]

        households.append(Household(
            id=f'HH_{i+1:05d}',
            region=region,
            dwelling_type=dwelling,
            household_size=size,
            monthly_consumption_kwh=round(consumption, 2),
            income_level=income,
            has_elderly=has_elderly,
            has_children=has_children,
            employment_status=employment,
        ))
    return households


# ─────────────────────────────────────────────
# EQUITY MODEL
# ─────────────────────────────────────────────
REGION_DEV = {'Nairobi': 0.8, 'Mombasa': 0.6, 'Kisumu': 0.4, 'Nakuru': 0.5, 'Rural': 0.2}
DWELLING_PROXY = {'Apartment': 0.7, 'House': 0.6, 'Informal': 0.2}

def income_proxy(h: Household) -> float:
    return DWELLING_PROXY.get(h.dwelling_type, 0.5) * 0.6 + REGION_DEV.get(h.region, 0.4) * 0.4

def vulnerability_score(h: Household) -> float:
    v = 0.0
    if h.employment_status == 'Unemployed': v += 0.4
    elif h.employment_status == 'Self-employed': v += 0.2
    if h.has_elderly: v += 0.2
    if h.has_children: v += 0.15
    if income_proxy(h) < 0.4: v += 0.25
    return min(v, 1.0)

def affordability_stress(h: Household, rate: float) -> float:
    bill = h.monthly_consumption_kwh * rate
    est_income = 15000 + income_proxy(h) * 85000
    return min((bill / est_income) / 0.05, 1.0)

def classify_household(h: Household, rate: float) -> Dict:
    vs = vulnerability_score(h)
    af = affordability_stress(h, rate)
    eq = vs * 0.6 + af * 0.4
    if eq >= 0.6:
        cat = 'Highly Vulnerable'
    elif eq >= 0.5:
        cat = 'Vulnerable'
    else:
        cat = 'Non-Vulnerable'
    return {
        'category': cat,
        'vulnerability_score': round(vs, 3),
        'affordability_stress': round(af, 3),
        'equity_score': round(eq, 3),
        'needs_subsidy': cat != 'Non-Vulnerable',
    }


# ─────────────────────────────────────────────
# TARIFF ENGINE
# ─────────────────────────────────────────────
BASE_RATE = 18.0

def tariff_consumption_only(h: Household) -> Dict:
    bill = h.monthly_consumption_kwh * BASE_RATE
    return {'tariff_name': 'Consumption-Only (Current)', 'monthly_bill': round(bill, 2),
            'rate_per_kwh': BASE_RATE, 'subsidy': 0}

def tariff_progressive(h: Household) -> Dict:
    c = h.monthly_consumption_kwh
    if c <= 50:
        bill = c * 15
    elif c <= 150:
        bill = 50*15 + (c-50)*18
    else:
        bill = 50*15 + 100*18 + (c-150)*22
    return {'tariff_name': 'Progressive Tiered', 'monthly_bill': round(bill, 2),
            'rate_per_kwh': round(bill/c, 2), 'subsidy': 0}

def tariff_lifeline(h: Household) -> Dict:
    c = h.monthly_consumption_kwh
    if c <= 50:
        bill = c * 12
        subsidy = c * (BASE_RATE - 12)
    else:
        bill = 50*12 + (c-50)*20
        subsidy = 50 * (BASE_RATE - 12)
    return {'tariff_name': 'Lifeline + Market', 'monthly_bill': round(bill, 2),
            'rate_per_kwh': round(bill/c, 2), 'subsidy': round(subsidy, 2)}

def tariff_equity_adjusted(h: Household) -> Dict:
    c = h.monthly_consumption_kwh
    cls = classify_household(h, BASE_RATE)
    if c <= 50:
        base = c * 15
    elif c <= 150:
        base = 50*15 + (c-50)*18
    else:
        base = 50*15 + 100*18 + (c-150)*22
    subsidy = base * 0.40 if cls['category'] == 'Highly Vulnerable' else (base * 0.20 if cls['category'] == 'Vulnerable' else 0)
    final = base - subsidy
    return {'tariff_name': 'Equity-Adjusted (Multi-Factor)', 'monthly_bill': round(final, 2),
            'rate_per_kwh': round(final/c, 2), 'subsidy': round(subsidy, 2),
            'equity_category': cls['category']}

def tariff_hybrid_smart(h: Household) -> Dict:
    c = h.monthly_consumption_kwh
    cls = classify_household(h, BASE_RATE)
    baseline = min(c, 40 + h.household_size * 5)
    discretionary = max(0, c - baseline)
    base = baseline * 10 + discretionary * 20
    subsidy = base * 0.35 if cls['category'] == 'Highly Vulnerable' else (base * 0.15 if cls['category'] == 'Vulnerable' else 0)
    final = base - subsidy
    return {'tariff_name': 'Hybrid Smart (AI-Optimized)', 'monthly_bill': round(final, 2),
            'rate_per_kwh': round(final/c, 2), 'subsidy': round(subsidy, 2),
            'equity_category': cls['category']}

def gini(values):
    sv = sorted(values)
    n = len(sv)
    total = sum(sv)
    if total == 0: return 0
    return max(0, (2 * sum((i+1)*v for i,v in enumerate(sv))) / (n * total) - (n+1)/n)

def simulate_population(households):
    tariff_fns = {
        'consumption_only': tariff_consumption_only,
        'progressive': tariff_progressive,
        'lifeline': tariff_lifeline,
        'equity_adjusted': tariff_equity_adjusted,
        'hybrid_smart': tariff_hybrid_smart,
    }
    simulations = []
    for h in households:
        simulations.append({
            'household_id': h.id,
            'consumption_kwh': h.monthly_consumption_kwh,
            'household_size': h.household_size,
            'region': h.region,
            'dwelling_type': h.dwelling_type,
            'income_level': h.income_level,
            'employment_status': h.employment_status,
            'tariffs': {k: fn(h) for k, fn in tariff_fns.items()}
        })

    aggregate = {}
    for key in tariff_fns:
        bills = [s['tariffs'][key]['monthly_bill'] for s in simulations]
        subsidies = [s['tariffs'][key].get('subsidy', 0) for s in simulations]
        aggregate[key] = {
            'tariff_name': simulations[0]['tariffs'][key]['tariff_name'],
            'avg_monthly_bill': round(sum(bills)/len(bills), 2),
            'median_monthly_bill': round(statistics.median(bills), 2),
            'total_monthly_subsidy': round(sum(subsidies), 2),
            'subsidy_per_household': round(sum(subsidies)/len(subsidies), 2),
            'bill_std_dev': round(statistics.stdev(bills), 2),
            'gini_coefficient': round(gini(bills), 3),
        }
    return simulations, aggregate


# ─────────────────────────────────────────────
# PRE-COMPUTE DATA ON STARTUP
# ─────────────────────────────────────────────
print("Generating synthetic data and running simulations...")
HOUSEHOLDS = generate_households(1000)
SIMULATIONS, AGGREGATE = simulate_population(HOUSEHOLDS)

# Equity classifications
CLASSIFICATIONS = [classify_household(h, BASE_RATE) for h in HOUSEHOLDS]
VULNERABLE_COUNT = sum(1 for c in CLASSIFICATIONS if c['needs_subsidy'])
HIGHLY_VULN_COUNT = sum(1 for c in CLASSIFICATIONS if c['category'] == 'Highly Vulnerable')

# Region breakdown
REGION_STATS = {}
for h, cls in zip(HOUSEHOLDS, CLASSIFICATIONS):
    r = h.region
    if r not in REGION_STATS:
        REGION_STATS[r] = {'total': 0, 'vulnerable': 0, 'highly_vulnerable': 0,
                           'avg_consumption': 0, 'consumptions': []}
    REGION_STATS[r]['total'] += 1
    REGION_STATS[r]['consumptions'].append(h.monthly_consumption_kwh)
    if cls['needs_subsidy']: REGION_STATS[r]['vulnerable'] += 1
    if cls['category'] == 'Highly Vulnerable': REGION_STATS[r]['highly_vulnerable'] += 1

for r in REGION_STATS:
    cs = REGION_STATS[r]['consumptions']
    REGION_STATS[r]['avg_consumption'] = round(sum(cs)/len(cs), 2)
    del REGION_STATS[r]['consumptions']

# Consumption distribution buckets
CONSUMPTION_DIST = {'0-50': 0, '51-100': 0, '101-150': 0, '151-200': 0, '200+': 0}
for h in HOUSEHOLDS:
    c = h.monthly_consumption_kwh
    if c <= 50: CONSUMPTION_DIST['0-50'] += 1
    elif c <= 100: CONSUMPTION_DIST['51-100'] += 1
    elif c <= 150: CONSUMPTION_DIST['101-150'] += 1
    elif c <= 200: CONSUMPTION_DIST['151-200'] += 1
    else: CONSUMPTION_DIST['200+'] += 1

print(f"Ready: {len(HOUSEHOLDS)} households, {VULNERABLE_COUNT} vulnerable ({round(VULNERABLE_COUNT/len(HOUSEHOLDS)*100,1)}%)")


# ─────────────────────────────────────────────
# HTTP SERVER + API
# ─────────────────────────────────────────────
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # suppress default logs

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(body))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html):
        body = html.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # ── API routes ──────────────────────────────
        if path == '/api/summary':
            self.send_json({
                'total_households': len(HOUSEHOLDS),
                'vulnerable_households': VULNERABLE_COUNT,
                'highly_vulnerable_households': HIGHLY_VULN_COUNT,
                'vulnerability_rate': round(VULNERABLE_COUNT / len(HOUSEHOLDS), 3),
                'highly_vulnerable_rate': round(HIGHLY_VULN_COUNT / len(HOUSEHOLDS), 3),
                'avg_consumption': round(sum(h.monthly_consumption_kwh for h in HOUSEHOLDS) / len(HOUSEHOLDS), 2),
                'avg_vulnerability_score': round(statistics.mean(c['vulnerability_score'] for c in CLASSIFICATIONS), 3),
                'avg_affordability_stress': round(statistics.mean(c['affordability_stress'] for c in CLASSIFICATIONS), 3),
            })

        elif path == '/api/tariff-comparison':
            result = {}
            for k, v in AGGREGATE.items():
                result[k] = {
                    'name': v['tariff_name'],
                    'avg_bill': v['avg_monthly_bill'],
                    'median_bill': v['median_monthly_bill'],
                    'total_subsidy': v['total_monthly_subsidy'],
                    'subsidy_per_hh': v['subsidy_per_household'],
                    'gini': v['gini_coefficient'],
                    'std_dev': v['bill_std_dev'],
                }
            self.send_json(result)

        elif path == '/api/region-stats':
            self.send_json(REGION_STATS)

        elif path == '/api/consumption-distribution':
            self.send_json(CONSUMPTION_DIST)

        elif path == '/api/vulnerability-breakdown':
            cats = {'Highly Vulnerable': 0, 'Vulnerable': 0, 'Non-Vulnerable': 0}
            for c in CLASSIFICATIONS:
                cats[c['category']] += 1
            self.send_json(cats)

        elif path == '/api/households':
            qs = urllib.parse.parse_qs(parsed.query)
            page = int(qs.get('page', ['1'])[0])
            per_page = int(qs.get('per_page', ['20'])[0])
            region_filter = qs.get('region', [None])[0]
            category_filter = qs.get('category', [None])[0]

            rows = []
            for h, cls in zip(HOUSEHOLDS, CLASSIFICATIONS):
                if region_filter and h.region != region_filter:
                    continue
                if category_filter and cls['category'] != category_filter:
                    continue
                d = h.to_dict()
                d['equity_category'] = cls['category']
                d['vulnerability_score'] = cls['vulnerability_score']
                d['affordability_stress'] = cls['affordability_stress']
                rows.append(d)

            total = len(rows)
            start = (page - 1) * per_page
            end = start + per_page
            self.send_json({'total': total, 'page': page, 'per_page': per_page,
                            'households': rows[start:end]})

        elif path.startswith('/api/household/'):
            hid = path.split('/')[-1]
            h = next((x for x in HOUSEHOLDS if x.id == hid), None)
            if not h:
                self.send_json({'error': 'Not found'}, 404)
                return
            cls = classify_household(h, BASE_RATE)
            tariffs = {
                'consumption_only': tariff_consumption_only(h),
                'progressive': tariff_progressive(h),
                'lifeline': tariff_lifeline(h),
                'equity_adjusted': tariff_equity_adjusted(h),
                'hybrid_smart': tariff_hybrid_smart(h),
            }
            self.send_json({'household': h.to_dict(), 'equity': cls, 'tariffs': tariffs})

        elif path == '/api/simulate':
            qs = urllib.parse.parse_qs(parsed.query)
            try:
                consumption = float(qs.get('consumption', ['100'])[0])
                size = int(qs.get('size', ['3'])[0])
                region = qs.get('region', ['Nairobi'])[0]
                dwelling = qs.get('dwelling', ['House'])[0]
                employment = qs.get('employment', ['Employed'])[0]
                has_elderly = qs.get('elderly', ['false'])[0] == 'true'
                has_children = qs.get('children', ['false'])[0] == 'true'
                income = qs.get('income', ['Middle'])[0]
            except Exception:
                self.send_json({'error': 'Invalid parameters'}, 400)
                return

            h = Household(
                id='CUSTOM',
                region=region,
                dwelling_type=dwelling,
                household_size=size,
                monthly_consumption_kwh=consumption,
                income_level=income,
                has_elderly=has_elderly,
                has_children=has_children,
                employment_status=employment,
            )
            cls = classify_household(h, BASE_RATE)
            tariffs = {
                'consumption_only': tariff_consumption_only(h),
                'progressive': tariff_progressive(h),
                'lifeline': tariff_lifeline(h),
                'equity_adjusted': tariff_equity_adjusted(h),
                'hybrid_smart': tariff_hybrid_smart(h),
            }
            self.send_json({'household': h.to_dict(), 'equity': cls, 'tariffs': tariffs})

        elif path == '/api/insights':
            co = AGGREGATE['consumption_only']
            ea = AGGREGATE['equity_adjusted']
            hs = AGGREGATE['hybrid_smart']
            self.send_json({
                'current': {'avg_bill': co['avg_monthly_bill'], 'gini': co['gini_coefficient'],
                            'vulnerable_rate': round(VULNERABLE_COUNT/len(HOUSEHOLDS), 3)},
                'equity_adjusted': {
                    'avg_bill': ea['avg_monthly_bill'],
                    'bill_change_pct': round((ea['avg_monthly_bill']-co['avg_monthly_bill'])/co['avg_monthly_bill']*100, 1),
                    'total_subsidy': ea['total_monthly_subsidy'],
                    'gini_improvement': round(co['gini_coefficient']-ea['gini_coefficient'], 3),
                },
                'hybrid_smart': {
                    'avg_bill': hs['avg_monthly_bill'],
                    'bill_change_pct': round((hs['avg_monthly_bill']-co['avg_monthly_bill'])/co['avg_monthly_bill']*100, 1),
                    'total_subsidy': hs['total_monthly_subsidy'],
                    'gini_improvement': round(co['gini_coefficient']-hs['gini_coefficient'], 3),
                },
            })

        # ── Frontend ────────────────────────────────
        elif path == '/' or path == '/index.html':
            self.send_html(get_html())

        else:
            self.send_json({'error': 'Not found'}, 404)


# ─────────────────────────────────────────────
# FRONTEND HTML (single-file React via CDN)
# ─────────────────────────────────────────────
def get_html():
    return open(os.path.join(os.path.dirname(__file__), 'frontend.html')).read()


if __name__ == '__main__':
    PORT = 8080
    server = http.server.HTTPServer(('0.0.0.0', PORT), Handler)
    print(f"\n{'='*60}")
    print(f"  EPRA Tariff Simulation Tool")
    print(f"  Open your browser: http://localhost:{PORT}")
    print(f"{'='*60}\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
