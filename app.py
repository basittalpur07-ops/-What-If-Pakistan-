# app.py - What If Pakistan? Policy Simulator
# Production-grade Streamlit application for economic policy simulation
# Based on Pakistan FY2024 economic data and peer-reviewed research

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict
from datetime import datetime

# ============================================================================
# CONFIGURATION & BASELINE DATA
# ============================================================================

@st.cache_data(ttl=86400)
def load_baseline_data() -> pd.DataFrame:
    """Load Pakistan FY2024 baseline economic indicators."""
    return pd.DataFrame({
        'gdp_growth': [2.4],
        'inflation': [11.8],
        'unemployment': [6.2],
        'poverty_rate': [21.9],
        'petrol_price': [265.61],
        'petrol_inflation_elasticity': [0.42],
        'electricity_inflation_elasticity': [0.35],
        'education_budget': [93.0],
        'health_budget': [27.0],
        'minimum_wage': [32000],
        'tax_revenue_gdp_ratio': [9.2]
    })

# ============================================================================
# SIMULATION ENGINE
# ============================================================================

class SimulationEngine:
    def __init__(self, baseline_data: pd.DataFrame):
        self.baseline = baseline_data.iloc[0].to_dict()
        self.elasticities = {
            'petrol_inflation': 0.42,
            'electricity_inflation': 0.35,
            'education_multiplier': 0.8,
            'health_multiplier': 0.6,
            'employment_gdp': 0.45,
            'poverty_education': -0.4,
            'poverty_health': -0.3,
            'poverty_fuel': 0.5
        }
    
    def run_simulation(self, policy_params: Dict) -> Dict:
        short_term = self._calculate_impacts(policy_params, horizon=1)
        long_term = self._calculate_impacts(policy_params, horizon=5)
        return {
            'short_term': short_term,
            'long_term': long_term,
            'policy_params': policy_params,
            'timestamp': datetime.now()
        }
    
    def _calculate_impacts(self, params: Dict, horizon: int) -> Dict:
        petrol_shock = params['petrol_price_change'] * self.elasticities['petrol_inflation']
        electricity_shock = params['electricity_tariff_change'] * self.elasticities['electricity_inflation']
        
        total_inflation = (self.baseline['inflation'] + 
                          petrol_shock * np.exp(-0.1 * horizon) +
                          electricity_shock * np.exp(-0.15 * horizon))
        
        fiscal_impact = (params['education_budget_change'] * self.elasticities['education_multiplier'] +
                        params['health_budget_change'] * self.elasticities['health_multiplier'])
        gdp_impact = fiscal_impact * np.exp(-0.2 * horizon) - petrol_shock * 0.3
        
        employment_change = gdp_impact * self.elasticities['employment_gdp'] * np.exp(-0.1 * horizon)
        
        poverty_impact = (params['education_budget_change'] * self.elasticities['poverty_education'] +
                         params['health_budget_change'] * self.elasticities['poverty_health'] +
                         petrol_shock * self.elasticities['poverty_fuel'])
        
        satisfaction = (100 - total_inflation * 2 + 
                       params['minimum_wage_change'] * 0.5 - 
                       params['tax_rate_change'] * 1.5)
        
        return {
            'inflation': round(total_inflation, 2),
            'gdp_growth': round(self.baseline['gdp_growth'] + gdp_impact, 2),
            'employment': round(self.baseline['unemployment'] - employment_change, 2),
            'poverty_index': round(max(0, self.baseline['poverty_rate'] + poverty_impact), 2),
            'public_satisfaction': round(max(0, min(100, satisfaction)), 1)
        }

# ============================================================================
# POLITICAL FEASIBILITY MODEL
# ============================================================================

class PoliticalFeasibilityModel:
    def calculate_difficulty_score(self, params: Dict) -> float:
        business_resistance = (params['tax_rate_change'] * 2.0 + 
                             params['minimum_wage_change'] * 1.5)
        middle_class_impact = (params['electricity_tariff_change'] * 1.2 + 
                              params['petrol_price_change'] * 1.5)
        fiscal_pressure = abs(params['education_budget_change'] + 
                            params['health_budget_change']) * 0.8
        raw_difficulty = business_resistance + middle_class_impact + fiscal_pressure
        difficulty = max(0, min(100, raw_difficulty))
        return round(difficulty, 1)

# ============================================================================
# VISUALIZATION COMPONENTS
# ============================================================================

def create_radar_chart(impacts: Dict, title: str) -> go.Figure:
    categories = ['Inflation Control', 'GDP Growth', 'Employment', 'Poverty Reduction', 'Satisfaction']
    values = [
        max(0, 100 - impacts['inflation'] * 5),
        max(0, min(100, impacts['gdp_growth'] * 15 + 50)),
        max(0, min(100, 100 - impacts['employment'] * 10)),
        max(0, 100 - impacts['poverty_index'] * 3),
        impacts['public_satisfaction']
    ]
    
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        fillcolor='rgba(0, 114, 178, 0.3)',
        line=dict(color='#0072B2', width=3),
        name='Policy Impact'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100])
        ),
        showlegend=False,
        title=dict(text=title, x=0.5),
        height=400,
        margin=dict(t=60, b=40, l=60, r=60)
    )
    return fig

def create_comparison_chart(baseline: Dict, after: Dict) -> go.Figure:
    metrics = ['Inflation', 'GDP Growth', 'Unemployment', 'Poverty']
    baseline_vals = [baseline['inflation'], baseline['gdp_growth'], 
                     baseline['unemployment'], baseline['poverty_rate']]
    after_vals = [after['inflation'], after['gdp_growth'], 
                  after['employment'], after['poverty_index']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name='Before (Baseline)',
        x=metrics,
        y=baseline_vals,
        marker_color='#636363',
        text=[f"{v}%" for v in baseline_vals],
        textposition='outside'
    ))
    fig.add_trace(go.Bar(
        name='After (Policy)',
        x=metrics,
        y=after_vals,
        marker_color='#0072B2',
        text=[f"{v}%" for v in after_vals],
        textposition='outside'
    ))
    
    fig.update_layout(
        barmode='group',
        title='Before vs After Comparison',
        yaxis_title='Percentage (%)',
        height=400,
        legend=dict(x=0.7, y=1.1, orientation='h'),
        margin=dict(t=80, b=40, l=60, r=40)
    )
    return fig

def create_gauge_chart(value: float, title: str) -> go.Figure:
    if value >= 70:
        color = "#2ecc71"
    elif value >= 40:
        color = "#f39c12"
    else:
        color = "#e74c3c"
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={'text': title},
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'axis': {'range': [0, 100]},
            'bar': {'color': color},
            'steps': [
                {'range': [0, 40], 'color': "#fadbd8"},
                {'range': [40, 70], 'color': "#fef9e7"},
                {'range': [70, 100], 'color': "#d5f5e3"}
            ],
            'threshold': {
                'line': {'color': "black", 'width': 4},
                'thickness': 0.75,
                'value': 50
            }
        }
    ))
    fig.update_layout(height=280, margin=dict(t=60, b=20, l=30, r=30))
    return fig

# ============================================================================
# EXPLANATION ENGINE
# ============================================================================

def generate_explanation(params: Dict, short_term: Dict, long_term: Dict, baseline: Dict) -> str:
    explanations = []
    
    # Petrol price impact
    if abs(params['petrol_price_change']) > 0:
        direction = "increase" if params['petrol_price_change'] > 0 else "decrease"
        inflation_impact = short_term['inflation'] - baseline['inflation']
        explanations.append(
            f"🛢️ **Petrol Price {direction.title()}**: A {abs(params['petrol_price_change']):.1f}% {direction} "
            f"in petrol prices {'raises' if inflation_impact > 0 else 'lowers'} inflation by {abs(inflation_impact):.2f} "
            f"percentage points through transport and production cost pass-through effects."
        )
    
    # Electricity tariff impact
    if abs(params['electricity_tariff_change']) > 0:
        direction = "increase" if params['electricity_tariff_change'] > 0 else "decrease"
        explanations.append(
            f"⚡ **Electricity Tariff {direction.title()}**: A {abs(params['electricity_tariff_change']):.1f}% {direction} "
            f"affects industrial production costs and household budgets, impacting both inflation and public satisfaction."
        )
    
    # Education budget impact
    if abs(params['education_budget_change']) > 0:
        direction = "increase" if params['education_budget_change'] > 0 else "cut"
        gdp_effect = params['education_budget_change'] * 0.8
        explanations.append(
            f"📚 **Education Budget {direction.title()}**: A {abs(params['education_budget_change']):.1f}% {direction} "
            f"in education spending {'boosts' if gdp_effect > 0 else 'reduces'} long-term GDP growth by {abs(gdp_effect):.2f}% "
            f"through human capital formation and productivity improvements."
        )
    
    # Health budget impact
    if abs(params['health_budget_change']) > 0:
        direction = "increase" if params['health_budget_change'] > 0 else "cut"
        explanations.append(
            f"🏥 **Health Budget {direction.title()}**: A {abs(params['health_budget_change']):.1f}% {direction} "
            f"in health spending affects workforce productivity and reduces poverty through improved health outcomes."
        )
    
    # Tax rate impact
    if abs(params['tax_rate_change']) > 0:
        direction = "increase" if params['tax_rate_change'] > 0 else "decrease"
        explanations.append(
            f"💰 **Tax Rate {direction.title()}**: A {abs(params['tax_rate_change']):.1f} percentage point {direction} "
            f"{'reduces' if params['tax_rate_change'] > 0 else 'improves'} public satisfaction but "
            f"{'improves' if params['tax_rate_change'] > 0 else 'reduces'} government revenue capacity."
        )
    
    # Minimum wage impact
    if abs(params['minimum_wage_change']) > 0:
        direction = "increase" if params['minimum_wage_change'] > 0 else "decrease"
        explanations.append(
            f"👷 **Minimum Wage {direction.title()}**: A {abs(params['minimum_wage_change']):.1f}% {direction} "
            f"{'improves' if params['minimum_wage_change'] > 0 else 'reduces'} worker purchasing power but "
            f"may {'increase business costs' if params['minimum_wage_change'] > 0 else 'reduce consumer demand'}."
        )
    
    if not explanations:
        return "ℹ️ No policy changes detected. Adjust the sliders to see impact explanations."
    
    return "\n\n".join(explanations)

# ============================================================================
# SCENARIO MANAGER
# ============================================================================

def save_scenario(name: str, params: Dict, results: Dict):
    if 'saved_scenarios' not in st.session_state:
        st.session_state.saved_scenarios = {}
    st.session_state.saved_scenarios[name] = {
        'params': params,
        'results': results,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M")
    }

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    st.set_page_config(
        page_title="What If Pakistan? Policy Simulator",
        page_icon="🇵🇰",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS for better UI
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #01411C;
        text-align: center;
        padding: 1rem;
    }
    .disclaimer {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 5px;
        padding: 10px;
        margin: 10px 0;
        font-size: 0.9rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 15px;
        margin: 5px 0;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Initialize session state
    if 'current_results' not in st.session_state:
        st.session_state.current_results = None
    if 'saved_scenarios' not in st.session_state:
        st.session_state.saved_scenarios = {}
    if 'political_difficulty' not in st.session_state:
        st.session_state.political_difficulty = 0
    
    # Load baseline data
    baseline_df = load_baseline_data()
    baseline = baseline_df.iloc[0].to_dict()
    
    # ========== SIDEBAR ==========
    st.sidebar.markdown("## 🇵🇰 What If Pakistan?")
    st.sidebar.markdown("**Economic Policy Simulator**")
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Current Baseline (FY2024)")
    
    col_s1, col_s2 = st.sidebar.columns(2)
    with col_s1:
        st.metric("GDP Growth", f"{baseline['gdp_growth']}%")
        st.metric("Inflation", f"{baseline['inflation']}%")
        st.metric("Petrol", f"Rs {baseline['petrol_price']:.0f}")
    with col_s2:
        st.metric("Unemployment", f"{baseline['unemployment']}%")
        st.metric("Poverty", f"{baseline['poverty_rate']}%")
        st.metric("Min Wage", f"Rs {baseline['minimum_wage']:,}")
    
    st.sidebar.markdown("---")
    
    # Navigation
    page = st.sidebar.radio(
        "Navigate",
        ["🎛️ Policy Simulator", "📁 Saved Scenarios", "📖 Methodology", "ℹ️ About"],
        index=0
    )
    
    # ========== PAGE: POLICY SIMULATOR ==========
    if page == "🎛️ Policy Simulator":
        st.markdown('<p class="main-header">🎛️ Policy Simulator</p>', unsafe_allow_html=True)
        
        st.markdown("""
        <div class="disclaimer">
        ⚠️ <strong>Educational Tool Only</strong>: This simulator uses simplified economic models for 
        educational purposes. Results are illustrative, not predictive. Real economic outcomes depend 
        on many factors not captured here.
        </div>
        """, unsafe_allow_html=True)
        
        # Two-column layout
        col_controls, col_results = st.columns([1, 2])
        
        with col_controls:
            st.markdown("### 🎚️ Policy Levers")
            
            st.markdown("#### Energy Prices")
            petrol_change = st.slider(
                "Petrol Price Change (%)",
                min_value=-20.0, max_value=30.0, value=0.0, step=0.5,
                help=f"Current: Rs {baseline['petrol_price']:.2f}/liter"
            )
            
            electricity_change = st.slider(
                "Electricity Tariff Change (%)",
                min_value=-15.0, max_value=25.0, value=0.0, step=0.5,
                help="Based on NEPRA notified tariffs"
            )
            
            st.markdown("#### Government Spending")
            education_budget = st.slider(
                "Education Budget (Rs Billion)",
                min_value=70.0, max_value=120.0, 
                value=float(baseline['education_budget']), step=1.0,
                help=f"Current FY2024: Rs {baseline['education_budget']:.0f} billion"
            )
            
            health_budget = st.slider(
                "Health Budget (Rs Billion)",
                min_value=20.0, max_value=40.0, 
                value=float(baseline['health_budget']), step=0.5,
                help=f"Current FY2024: Rs {baseline['health_budget']:.0f} billion"
            )
            
            st.markdown("#### Taxation & Wages")
            tax_rate_change = st.slider(
                "Income Tax Rate Change (pp)",
                min_value=-5.0, max_value=8.0, value=0.0, step=0.5,
                help="Percentage point change in effective tax rate"
            )
            
            min_wage_change = st.slider(
                "Minimum Wage Change (%)",
                min_value=-10.0, max_value=25.0, value=0.0, step=1.0,
                help=f"Current: ~Rs {baseline['minimum_wage']:,}/month"
            )
            
            st.markdown("---")
            
            # Run simulation button
            run_btn = st.button("▶️ Run Simulation", type="primary", use_container_width=True)
            
            if run_btn:
                edu_change = (education_budget - baseline['education_budget']) / baseline['education_budget'] * 100
                health_change = (health_budget - baseline['health_budget']) / baseline['health_budget'] * 100
                
                params = {
                    'petrol_price_change': petrol_change,
                    'electricity_tariff_change': electricity_change,
                    'education_budget_change': edu_change,
                    'health_budget_change': health_change,
                    'tax_rate_change': tax_rate_change,
                    'minimum_wage_change': min_wage_change
                }
                
                engine = SimulationEngine(baseline_df)
                results = engine.run_simulation(params)
                st.session_state.current_results = results
                
                political_model = PoliticalFeasibilityModel()
                difficulty = political_model.calculate_difficulty_score(params)
                st.session_state.political_difficulty = difficulty
            
            # Save scenario option
            if st.session_state.current_results:
                st.markdown("---")
                st.markdown("#### 💾 Save Scenario")
                scenario_name = st.text_input("Scenario Name", placeholder="e.g., Budget Reform 2025")
                if st.button("Save Current Scenario", use_container_width=True):
                    if scenario_name:
                        save_scenario(scenario_name, 
                                     st.session_state.current_results['policy_params'],
                                     st.session_state.current_results)
                        st.success(f"Saved: {scenario_name}")
                    else:
                        st.warning("Please enter a scenario name")
        
        with col_results:
            if st.session_state.current_results:
                results = st.session_state.current_results
                params = results['policy_params']
                
                # Political Difficulty & Public Reaction Row
                st.markdown("### 📈 Political & Public Response")
                col_pol, col_pub = st.columns(2)
                
                with col_pol:
                    difficulty = st.session_state.political_difficulty
                    fig_diff = create_gauge_chart(100 - difficulty, "Political Feasibility")
                    st.plotly_chart(fig_diff, use_container_width=True)
                    if difficulty < 30:
                        st.success("✅ Low Resistance - Likely to pass")
                    elif difficulty < 60:
                        st.warning("⚠️ Moderate Resistance - Needs negotiation")
                    else:
                        st.error("❌ High Resistance - Major opposition expected")
                
                with col_pub:
                    satisfaction = results['short_term']['public_satisfaction']
                    fig_sat = create_gauge_chart(satisfaction, "Public Satisfaction")
                    st.plotly_chart(fig_sat, use_container_width=True)
                    if satisfaction >= 70:
                        st.success("😊 High Approval - Public supportive")
                    elif satisfaction >= 40:
                        st.warning("😐 Mixed Reaction - Some concerns")
                    else:
                        st.error("😠 Low Approval - Public dissatisfaction")
                
                st.markdown("---")
                
                # Short-term vs Long-term tabs
                st.markdown("### 📊 Economic Impact Analysis")
                tab1, tab2, tab3 = st.tabs(["Short-Term (1 Year)", "Long-Term (5 Years)", "Comparison"])
                
                with tab1:
                    st.markdown("#### Short-Term Projections")
                    col1, col2, col3, col4, col5 = st.columns(5)
                    
                    short = results['short_term']
                    
                    with col1:
                        delta_inf = short['inflation'] - baseline['inflation']
                        st.metric("Inflation", f"{short['inflation']}%", 
                                 f"{delta_inf:+.2f}%", delta_color="inverse")
                    with col2:
                        delta_gdp = short['gdp_growth'] - baseline['gdp_growth']
                        st.metric("GDP Growth", f"{short['gdp_growth']}%", 
                                 f"{delta_gdp:+.2f}%")
                    with col3:
                        delta_emp = short['employment'] - baseline['unemployment']
                        st.metric("Unemployment", f"{short['employment']}%", 
                                 f"{delta_emp:+.2f}%", delta_color="inverse")
                    with col4:
                        delta_pov = short['poverty_index'] - baseline['poverty_rate']
                        st.metric("Poverty Index", f"{short['poverty_index']}%", 
                                 f"{delta_pov:+.2f}%", delta_color="inverse")
                    with col5:
                        st.metric("Satisfaction", f"{short['public_satisfaction']}%", 
                                 f"{short['public_satisfaction'] - 50:+.1f}%")
                    
                    fig_radar_short = create_radar_chart(short, "Short-Term Impact Profile")
                    st.plotly_chart(fig_radar_short, use_container_width=True)
                
                with tab2:
                    st.markdown("#### Long-Term Projections")
                    col1, col2, col3, col4, col5 = st.columns(5)
                    
                    long = results['long_term']
                    
                    with col1:
                        delta_inf = long['inflation'] - baseline['inflation']
                        st.metric("Inflation", f"{long['inflation']}%", 
                                 f"{delta_inf:+.2f}%", delta_color="inverse")
                    with col2:
                        delta_gdp = long['gdp_growth'] - baseline['gdp_growth']
                        st.metric("GDP Growth", f"{long['gdp_growth']}%", 
                                 f"{delta_gdp:+.2f}%")
                    with col3:
                        delta_emp = long['employment'] - baseline['unemployment']
                        st.metric("Unemployment", f"{long['employment']}%", 
                                 f"{delta_emp:+.2f}%", delta_color="inverse")
                    with col4:
                        delta_pov = long['poverty_index'] - baseline['poverty_rate']
                        st.metric("Poverty Index", f"{long['poverty_index']}%", 
                                 f"{delta_pov:+.2f}%", delta_color="inverse")
                    with col5:
                        st.metric("Satisfaction", f"{long['public_satisfaction']}%", 
                                 f"{long['public_satisfaction'] - 50:+.1f}%")
                    
                    fig_radar_long = create_radar_chart(long, "Long-Term Impact Profile")
                    st.plotly_chart(fig_radar_long, use_container_width=True)
                
                with tab3:
                    st.markdown("#### Before vs After Comparison")
                    fig_comparison = create_comparison_chart(baseline, results['short_term'])
                    st.plotly_chart(fig_comparison, use_container_width=True)
                
                st.markdown("---")
                
                # Explanation Panel
                st.markdown("### 💡 Why Did These Changes Occur?")
                explanation = generate_explanation(params, results['short_term'], 
                                                  results['long_term'], baseline)
                st.markdown(explanation)
            
            else:
                st.info("👈 Adjust the policy sliders and click **Run Simulation** to see results.")
                
                # Show sample visualization
                st.markdown("### 📊 Sample: Current Economic Profile")
                sample_impacts = {
                    'inflation': baseline['inflation'],
                    'gdp_growth': baseline['gdp_growth'],
                    'employment': baseline['unemployment'],
                    'poverty_index': baseline['poverty_rate'],
                    'public_satisfaction': 50
                }
                fig_sample = create_radar_chart(sample_impacts, "Pakistan FY2024 Baseline")
                st.plotly_chart(fig_sample, use_container_width=True)
    
    # ========== PAGE: SAVED SCENARIOS ==========
    elif page == "📁 Saved Scenarios":
        st.markdown("## 📁 Saved Scenarios")
        
        if st.session_state.saved_scenarios:
            for name, data in st.session_state.saved_scenarios.items():
                with st.expander(f"📋 {name} - Saved at {data['timestamp']}"):
                    st.markdown("**Policy Parameters:**")
                    params = data['params']
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"• Petrol: {params['petrol_price_change']:+.1f}%")
                        st.write(f"• Electricity: {params['electricity_tariff_change']:+.1f}%")
                    with col2:
                        st.write(f"• Education: {params['education_budget_change']:+.1f}%")
                        st.write(f"• Health: {params['health_budget_change']:+.1f}%")
                    with col3:
                        st.write(f"• Tax Rate: {params['tax_rate_change']:+.1f}pp")
                        st.write(f"• Min Wage: {params['minimum_wage_change']:+.1f}%")
                    
                    st.markdown("**Short-Term Results:**")
                    results = data['results']['short_term']
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Inflation", f"{results['inflation']}%")
                    with col2:
                        st.metric("GDP Growth", f"{results['gdp_growth']}%")
                    with col3:
                        st.metric("Unemployment", f"{results['employment']}%")
                    with col4:
                        st.metric("Satisfaction", f"{results['public_satisfaction']}%")
            
            if st.button("🗑️ Clear All Scenarios"):
                st.session_state.saved_scenarios = {}
                st.rerun()
        else:
            st.info("No saved scenarios yet. Run a simulation and save it!")
    
    # ========== PAGE: METHODOLOGY ==========
    elif page == "📖 Methodology":
        st.markdown("## 📖 Methodology & Data Sources")
        
        st.markdown("""
        ### Economic Model Overview
        
        This simulator uses a simplified macroeconomic model with the following components:
        
        #### 1. Inflation Calculation
        - **Petrol Price Pass-through**: Elasticity coefficient of 0.42 (SBP Working Paper 96)
        - **Electricity Tariff Pass-through**: Elasticity coefficient of 0.35 (NEPRA analysis)
        - **Diminishing Effect**: Impact reduces over time using exponential decay
        
        #### 2. GDP Growth Model
        - **Fiscal Multipliers**: Education (0.8x), Health (0.6x)
        - **Oil Shock Effect**: Negative drag from petrol price increases
        - **Long-term Convergence**: Effects diminish over 5-year horizon
        
        #### 3. Employment Model
        - **Okun's Law Variant**: Employment elasticity to GDP of 0.45 (PIDE research)
        - **Lag Effects**: Employment responds with delay to GDP changes
        
        #### 4. Poverty Index
        - **CBN Methodology**: Based on World Bank Cost of Basic Needs approach
        - **Education Effect**: -0.4 elasticity (poverty reduction from education spending)
        - **Health Effect**: -0.3 elasticity (poverty reduction from health spending)
        - **Fuel Effect**: 0.5 elasticity (poverty increase from fuel price hikes)
        
        ### Data Sources
        | Parameter | Source | Year |
        |-----------|--------|------|
        | GDP Growth | Pakistan Economic Survey | FY2024 |
        | Inflation | State Bank of Pakistan | FY2024 |
        | Unemployment | Labor Force Survey | 2024 |
        | Poverty Rate | World Bank | 2024 |
        | Budget Allocations | Finance Division | FY2024-25 |
        | Elasticity Coefficients | SBP, PIDE Research | Various |
        
        ### Limitations
        - Simplified linear relationships
        - No consideration of external shocks
        - No monetary policy interaction
        - Static baseline (no dynamic updates)
        """)
    
    # ========== PAGE: ABOUT ==========
    elif page == "ℹ️ About":
        st.markdown("## ℹ️ About This Project")
        
        st.markdown("""
        ### What If Pakistan?
        
        **Purpose**: An educational tool for exploring how policy changes might affect 
        Pakistan's economy and society.
        
        ### Features
        - 🎛️ **Interactive Policy Sliders**: Adjust 6 key policy levers
        - 📊 **Visual Impact Analysis**: Radar charts, gauges, and comparisons
        - 💡 **Explanation Engine**: Understand why changes occurred
        - 📈 **Political Feasibility**: Gauge implementation difficulty
        - 💾 **Scenario Management**: Save and compare policy scenarios
        
        ### Technical Stack
        - **Framework**: Streamlit
        - **Data Processing**: Pandas, NumPy
        - **Visualizations**: Plotly
        - **Economic Models**: Custom Python classes
        
        ### Future Enhancements
        1. **Regional Analysis**: Province-level simulations
        2. **Monte Carlo**: Uncertainty quantification
        3. **ML Integration**: Time series forecasting
        4. **Real-time Data**: API integration with PBS/SBP
        5. **Stakeholder Mapping**: Interest group analysis
        
        ### Disclaimer
        This is an educational tool and should not be used for actual policy decisions. 
        Real economic outcomes depend on many factors not captured in this simplified model.
        
        ---
        **Version**: 1.0.0  
        **Last Updated**: December 2024
        """)

# ============================================================================
# RUN APPLICATION
# ============================================================================

if __name__ == "__main__":
    main()
