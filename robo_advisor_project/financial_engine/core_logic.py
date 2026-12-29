import math
from datetime import date
from dateutil.relativedelta import relativedelta

# --- 1. ASSET UNIVERSE ---
ASSETS = {
    "MM_USD": {"name": "USD Money Market", "group": "Cash & Liquidity", "ret": 0.045, "vol": 0.01},
    "MM_LOCAL": {"name": "Local Money Market", "group": "Cash & Liquidity", "ret": 0.10, "vol": 0.02},
    "BOND_DM_GOV": {"name": "Developed Market Govt Bonds", "group": "Fixed Income", "ret": 0.03, "vol": 0.04},
    "BOND_IG_USD": {"name": "Global Investment Grade Bonds", "group": "Fixed Income", "ret": 0.05, "vol": 0.05},
    "BOND_EM_USD": {"name": "Emerging Market Sovereign Bonds (USD)", "group": "Fixed Income", "ret": 0.075, "vol": 0.08},
    "EQ_GLOBAL": {"name": "Global Equity Index", "group": "Equities", "ret": 0.085, "vol": 0.15},
    "EQ_EM": {"name": "Emerging Markets Equity", "group": "Equities", "ret": 0.10, "vol": 0.18},
    "EQ_AFRICA": {"name": "Africa Equity Sleeve", "group": "Equities", "ret": 0.12, "vol": 0.20},
    "REIT_GLOBAL": {"name": "Global REITs", "group": "Real Assets", "ret": 0.065, "vol": 0.12},
    "INFRA_GLOBAL": {"name": "Global Listed Infrastructure", "group": "Real Assets", "ret": 0.065, "vol": 0.10},
    "ALT_PRIVATE_CREDIT": {"name": "Private Credit", "group": "Private Markets", "ret": 0.12, "vol": 0.06},
    "ALT_PRIVATE_EQUITY": {"name": "Private Equity / VC", "group": "Private Markets", "ret": 0.15, "vol": 0.20},
    "COM_GOLD": {"name": "Gold", "group": "Commodities", "ret": 0.035, "vol": 0.12},
    "CRYPTO_CORE": {"name": "Core Crypto (BTC/ETH)", "group": "Digital Assets", "ret": 0.25, "vol": 0.75}
}

# --- 2. MODEL PORTFOLIOS ---
PORTFOLIOS = {
    "DEFENSIVE": {
        "key": "DEFENSIVE", "name": "Defensive", "range": "3–5% p.a.",
        "weights": {"MM_USD": 0.25, "MM_LOCAL": 0.25, "BOND_DM_GOV": 0.25, "BOND_IG_USD": 0.15, "COM_GOLD": 0.10}
    },
    "CONSERVATIVE": {
        "key": "CONSERVATIVE", "name": "Conservative", "range": "5–6.5% p.a.",
        "weights": {"MM_USD": 0.10, "MM_LOCAL": 0.10, "BOND_DM_GOV": 0.25, "BOND_IG_USD": 0.20, "BOND_EM_USD": 0.10, "EQ_GLOBAL": 0.15, "COM_GOLD": 0.10}
    },
    "BALANCED": {
        "key": "BALANCED", "name": "Balanced", "range": "6.5–8.5% p.a.",
        "weights": {"EQ_GLOBAL": 0.35, "EQ_EM": 0.10, "BOND_IG_USD": 0.15, "BOND_EM_USD": 0.10, "REIT_GLOBAL": 0.10, "INFRA_GLOBAL": 0.05, "MM_USD": 0.05, "COM_GOLD": 0.10}
    },
    "GROWTH": {
        "key": "GROWTH", "name": "Growth", "range": "8.5–10.5% p.a.",
        "weights": {"EQ_GLOBAL": 0.45, "EQ_EM": 0.15, "EQ_AFRICA": 0.10, "BOND_EM_USD": 0.10, "ALT_PRIVATE_CREDIT": 0.10, "REIT_GLOBAL": 0.05, "COM_GOLD": 0.05}
    },
    "HIGH_GROWTH": {
        "key": "HIGH_GROWTH", "name": "High Growth", "range": "10.5–14% p.a.",
        "weights": {"EQ_GLOBAL": 0.40, "EQ_EM": 0.20, "EQ_AFRICA": 0.10, "ALT_PRIVATE_EQUITY": 0.15, "ALT_PRIVATE_CREDIT": 0.10, "CRYPTO_CORE": 0.05}
    }
}

PRIVATE_CODES = {"ALT_PRIVATE_CREDIT", "ALT_PRIVATE_EQUITY"}
CRYPTO_CODES = {"CRYPTO_CORE"}

# --- 3. HELPER FUNCTIONS ---

def get_horizon(goal_date_str):
    """Calculates years and months until goal date."""
    if not goal_date_str:
        return 10.0, 120 # Default 10 years
    try:
        target = date.fromisoformat(goal_date_str + '-01')
        today = date.today()
        diff = relativedelta(target, today)
        months = diff.years * 12 + diff.months
        if months < 1: months = 1
        return months / 12, months
    except ValueError:
        return 10.0, 120

def get_portfolio_return(weights):
    ret = 0.0
    for code, w in weights.items():
        if code in ASSETS:
            ret += w * ASSETS[code]["ret"]
    return ret

def get_portfolio_volatility(weights):
    # Simplified calculation for this demo (weighted average risk)
    # Production would use a covariance matrix
    vol = 0.0
    for code, w in weights.items():
        if code in ASSETS:
            vol += w * ASSETS[code]["vol"]
    # Adjust for diversification benefit (heuristic 15% reduction)
    return vol * 0.85 

def future_value(monthly, annual_ret, months):
    if months <= 0: return 0
    r = annual_ret / 12
    if r == 0: return monthly * months
    return monthly * (((1 + r) ** months - 1) / r)

def required_monthly(target_amount, annual_ret, months):
    if months <= 0 or target_amount <= 0: return 0
    r = annual_ret / 12
    if r == 0: return target_amount / months
    return target_amount * (r / ((1 + r) ** months - 1))

# --- 4. GLIDE PATH LOGIC (NEW) ---

def blend_portfolios(port_a, port_b, weight_a):
    """
    Helper to merge two portfolios. 
    weight_a is how much of Port A we want (0.0 to 1.0).
    """
    weight_b = 1.0 - weight_a
    new_weights = {}
    
    # Get all unique asset keys from both portfolios
    all_keys = set(port_a["weights"].keys()) | set(port_b["weights"].keys())
    
    for key in all_keys:
        w_a = port_a["weights"].get(key, 0)
        w_b = port_b["weights"].get(key, 0)
        # Calculate weighted average
        new_weights[key] = (w_a * weight_a) + (w_b * weight_b)
        
    return {
        "name": f"Blended ({int(weight_a*100)}% {port_a['name']})",
        "weights": new_weights
    }

def get_blended_portfolio(years):
    """
    Returns a weighted mix of portfolios based on exact time horizon.
    This creates a linear Glide Path.
    """
    # 1. Long Term (15+ years): 100% High Growth
    if years >= 15:
        return PORTFOLIOS["HIGH_GROWTH"]

    # 2. Transition: High Growth -> Growth (15 years down to 10 years)
    elif years >= 10:
        ratio = (years - 10) / 5.0 
        return blend_portfolios(PORTFOLIOS["HIGH_GROWTH"], PORTFOLIOS["GROWTH"], ratio)

    # 3. Transition: Growth -> Balanced (10 years down to 5 years)
    elif years >= 5:
        ratio = (years - 5) / 5.0
        return blend_portfolios(PORTFOLIOS["GROWTH"], PORTFOLIOS["BALANCED"], ratio)

    # 4. Transition: Balanced -> Defensive (5 years down to 0 years)
    else:
        ratio = years / 5.0
        return blend_portfolios(PORTFOLIOS["BALANCED"], PORTFOLIOS["DEFENSIVE"], ratio)

def optimize_weights(base_port, enable_private, enable_crypto):
    weights = base_port["weights"].copy()
    
    # Filter out restricted assets
    for code in list(weights.keys()):
        if not enable_private and code in PRIVATE_CODES:
            del weights[code]
        if not enable_crypto and code in CRYPTO_CODES:
            del weights[code]
            
    # Normalize weights to sum to 100%
    total = sum(weights.values())
    if total == 0: return PORTFOLIOS["DEFENSIVE"]["weights"] # Fallback
    
    return {k: v / total for k, v in weights.items()}

# --- 5. MAIN ANALYSIS ENGINE ---

def analyze_plan(data):
    """
    Main entry point. Receives the full user data object, 
    calculates projections, and returns enriched data.
    """
    risk_band = data.get('risk', {}).get('band', 'Balanced')
    enable_private = data.get('risk', {}).get('enablePrivate', False)
    enable_crypto = data.get('risk', {}).get('enableCrypto', False)
    
    monthly_contrib = float(data.get('contributions', {}).get('targetMonthly') or 0)
    if monthly_contrib == 0:
        monthly_contrib = float(data.get('contributions', {}).get('minMonthly') or 0)

    results = []

    for goal in data.get('goals', []):
        years, months = get_horizon(goal.get('date'))
        amount = float(goal.get('amount') or 0)
        
        # --- LOGIC UPDATE: SELECT PORTFOLIO WITH GLIDE PATH ---
        
        if goal.get('category') == "Health":
            # Health goals are critical, so we override glide path with conservative logic
            base_port = PORTFOLIOS["DEFENSIVE"] if years < 5 else PORTFOLIOS["CONSERVATIVE"]
        else:
            # All other goals use the smooth Glide Path
            base_port = get_blended_portfolio(years)
        
        # -----------------------------------------------------

        # 2. Optimize Weights (Handle Toggles)
        final_weights = optimize_weights(base_port, enable_private, enable_crypto)
        
        # 3. Metrics
        p_ret = get_portfolio_return(final_weights)
        p_vol = get_portfolio_volatility(final_weights)
        
        # 4. Projections
        fv = future_value(monthly_contrib, p_ret, months)
        req_contrib = required_monthly(amount, p_ret, months)
        
        feasibility = fv / amount if amount > 0 else 0
        
        status = "On Track"
        if feasibility < 0.9: status = "Shortfall"
        if feasibility > 1.1:
            status = "Surplus"

        # Enhance the goal object with analysis
        goal['analysis'] = {
            'years': round(years, 1),
            'portfolio_name': base_port['name'],
            'expected_return': round(p_ret * 100, 2),
            'volatility': round(p_vol * 100, 2),
            'final_weights': final_weights,
            'future_value': round(fv, 2),
            'required_monthly': round(req_contrib, 2),
            'feasibility_score': round(feasibility, 2),
            'status': status
        }
        results.append(goal)

    data['goals'] = results
    return data
