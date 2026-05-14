import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from simulation import SupplyChainTier


def section(number, title, color):
    st.markdown(f"""
        <div style="
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 1.5rem 0 0.75rem 0;
            padding-bottom: 8px;
            border-bottom: 0.5px solid #e0e0e0;
        ">
            <div style="
                width: 8px; height: 8px;
                border-radius: 50%;
                background: {color};
            "></div>
            <span style="
                font-size: 11px;
                font-weight: 600;
                color: gray;
                letter-spacing: 0.08em;
                text-transform: uppercase;
            ">{number} — {title}</span>
        </div>
    """, unsafe_allow_html=True)

# ── Page config ───────────────────────────────────────────
st.set_page_config(page_title="Bullwhip Simulator", layout="wide")

st.title("🏭 The Bullwhip Effect Simulator")
st.markdown("""
A **Monte Carlo simulation** of a 4-tier supply chain.
Adjust the parameters on the left and watch how the bullwhip changes.
""")

# ── Sidebar Controls ──────────────────────────────────────
st.sidebar.header("⚙️ Simulation Parameters")

num_periods  = st.sidebar.number_input("Simulation Length (weeks)", min_value=1, max_value=100, value=52, step=1)
mean_demand  =st.sidebar.number_input("Average Customer Demand", min_value=10, max_value=200, value=50, step=1)
std_demand  = st.sidebar.number_input("Demand Variability (std)", min_value=1,  max_value=50,  value=10, step=1)
random_seed = st.sidebar.number_input("Random Seed", min_value=1,  max_value=100, value=77, step=1)

st.sidebar.markdown("---")
st.sidebar.subheader("📦 Inventory Policy")
policy = st.sidebar.radio("Policy", ["(s,S) Policy", "Fixed Period Policy"])
review_period = None
if policy == "Fixed Period Policy":
    review_period = st.sidebar.slider("Review Period (weeks)", 1, 8, 4)

st.sidebar.markdown("---")
st.sidebar.subheader("🏪 Lead Times (weeks)")
lt_retailer    = st.sidebar.number_input("Retailer Lead Time", min_value=1,  max_value=100, value=15, step=1)
lt_distributor = st.sidebar.number_input("Distributor  Lead Time", min_value=1,  max_value=100, value=15, step=1)
lt_wholesaler  = st.sidebar.number_input("Wholesaler Lead Time", min_value=1,  max_value=100, value=15, step=1)
lt_factory     = st.sidebar.number_input("Factory Lead Time", min_value=1,  max_value=100, value=15, step=1)

st.sidebar.markdown("---")
st.sidebar.subheader("🛡️ Safety Stock (s values)")
s_retailer    =st.sidebar.number_input("Retailer", min_value=1,  max_value=100, value=15, step=1)
s_distributor = st.sidebar.number_input("Distributor ", min_value=1,  max_value=100, value=15, step=1)
s_wholesaler  = st.sidebar.number_input("Wholesaler", min_value=1,  max_value=100, value=15, step=1)
s_factory     = st.sidebar.number_input("Factory", min_value=1,  max_value=100, value=15, step=1)

pol = "sS" if policy == "(s,S) Policy" else "fixed_period"
rp  = review_period if review_period else 4
np.random.seed(random_seed)
customer_demand = np.random.normal(mean_demand, std_demand, num_periods)
customer_demand = np.maximum(customer_demand, 0)

retailer = SupplyChainTier("Retailer",s_retailer,s_retailer*5,lt_retailer,s_retailer * 5,pol,rp,s_retailer * 5)
distributor = SupplyChainTier("Distrubuter",s_distributor,s_distributor*5,lt_distributor,s_distributor*5, pol,rp,s_distributor*5)
wholesaler = SupplyChainTier("Wholesaler",s_wholesaler,s_wholesaler*5,lt_wholesaler,s_wholesaler*5,pol,rp,s_wholesaler*5)
factory = SupplyChainTier("Factory",s_factory,s_factory*5,lt_factory,s_factory*5, pol,rp,s_factory* 5)

for week in range(num_periods):
    demand            = customer_demand[week]
    retailer_order    = retailer.step(demand)
    distributor_order = distributor.step(retailer_order)
    wholesaler_order  = wholesaler.step(distributor_order)
    factory_order     = factory.step(wholesaler_order)

# ── Metrics Row ────────────────────────────────────────────
section("01", "simulation parameters", "#378ADD")
base_var = np.var(customer_demand)

col1, col2, col3, col4 = st.columns(4)
tiers = [retailer, distributor, wholesaler, factory]
cols  = [col1, col2, col3, col4]
emojis = ["🏪", "🚚", "🏬", "🏭"]

for col, tier, emoji in zip(cols, tiers, emojis):
    ratio = np.var(tier.order_history) / base_var
    col.metric(label=f"{emoji} {tier.name}", value=f"{ratio:.1f}x",
               delta=f"{ratio - 1:.1f}x above baseline",
               delta_color="inverse")

weeks = list(range(1, num_periods + 1))

# ── Bullwhip Chart ─────────────────────────────────────────
section("02", "variance amplification", "#E24B4A")

plot_data = [
    ("Customer Demand",   customer_demand,          "steelblue"),
    ("Retailer Orders",   retailer.order_history,   "darkorange"),
    ("Wholesaler Orders", wholesaler.order_history, "green"),
    ("Factory Orders",    factory.order_history,    "red"),
]

plt.style.use("seaborn-v0_8-whitegrid")

fig, ax = plt.subplots(figsize=(14, 6))

# each tier gets a line + filled area underneath
ax.fill_between(weeks, customer_demand,
                alpha=0.25, color="steelblue")
ax.plot(weeks, customer_demand, color="steelblue",
        linewidth=2, label="Customer Demand", marker="o",
        markersize=3)

ax.fill_between(weeks, retailer.order_history,
                alpha=0.20, color="darkorange")
ax.plot(weeks, retailer.order_history, color="darkorange",
        linewidth=2, label="Retailer Orders", marker="o",
        markersize=3)

ax.fill_between(weeks, wholesaler.order_history,
                alpha=0.20, color="green")
ax.plot(weeks, wholesaler.order_history, color="green",
        linewidth=2, label="Wholesaler Orders", marker="o",
        markersize=3)

ax.fill_between(weeks, factory.order_history,
                alpha=0.20, color="red")
ax.plot(weeks, factory.order_history, color="red",
        linewidth=2, label="Factory Orders", marker="o",
        markersize=3)

# styling
ax.set_title("Order signals across all tiers",
             fontsize=13, fontweight='bold', loc='left', pad=10)
ax.set_xlabel("Week", fontsize=10)
ax.set_ylabel("Units ordered", fontsize=10)
ax.legend(fontsize=9, loc="upper right",
          framealpha=0.9, edgecolor="lightgray")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()
st.pyplot(fig)


# ── Inventory Chart ────────────────────────────────────────
section("03", "order signals across tiers", "#1D9E75")
fig2, ax2 = plt.subplots(figsize=(14, 6))
for tier, color in zip(tiers, ["darkorange", "green", "purple", "red"]):
    ax2.plot(weeks, tier.inventory_history, label=tier.name,
             color=color, linewidth=1.5)
ax2.axhline(0, color='black', linestyle='--', linewidth=0.8, label='Stockout line')
ax2.set_title("Inventory Levels — All Tiers", fontweight='bold')
ax2.set_ylabel("Units in Stock")
ax2.set_xlabel("Week")
ax2.legend()
ax2.grid(True, alpha=0.3)
st.pyplot(fig2)

# ── Data Table ─────────────────────────────────────────────
with st.expander("📋 Show Raw Data Table"):
    results = pd.DataFrame({
        "Week"              : weeks,
        "Customer_Demand"   : list(customer_demand),
        "Retailer_Orders"   : retailer.order_history,
        "Distributor_Orders": distributor.order_history,
        "Wholesaler_Orders" : wholesaler.order_history,
        "Factory_Orders"    : factory.order_history,
    })
    st.dataframe(results.round(1), use_container_width=True)

st.sidebar.markdown("---")
