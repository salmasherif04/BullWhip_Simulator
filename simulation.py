import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Simulation settings
NUM_PERIODS = 52
MEAN_DEMAND = 50
STD_DEMAND = 10

np.random.seed(77)
customer_demand = np.random.normal(MEAN_DEMAND, STD_DEMAND, NUM_PERIODS)
customer_demand = np.maximum(customer_demand, 0)

class SupplyChainTier:
    def __init__(self, name, s, S, lead_time, initial_inventory,
                 policy="sS", review_period=4, order_up_to=None):
        self.name = name
        self.s = s
        self.S = S
        self.lead_time = lead_time
        self.inventory = initial_inventory
        self.policy = policy
        self.review_period = review_period
        self.order_up_to = order_up_to if order_up_to else S
        self.order_pipeline = [0] * lead_time
        self.inventory_history = []
        self.order_history = []
        self.week = 0

    def step(self, demand):
        self.week += 1  # ✅ Fix 1: increment week counter every step

        arriving_shipment = self.order_pipeline.pop(0)
        self.inventory += arriving_shipment

        fulfilled = min(self.inventory, demand)
        self.inventory -= fulfilled

        if self.policy == "sS":
            if self.inventory <= self.s:
                order_qty = max(self.S - self.inventory, 0)
            else:
                order_qty = 0
        elif self.policy == "fixed_period":
            if self.week % self.review_period == 0:
                order_qty = max(self.order_up_to - self.inventory, 0)
            else:
                order_qty = 0

        self.order_pipeline.append(order_qty)
        self.inventory_history.append(self.inventory)
        self.order_history.append(order_qty)
        return order_qty


def run_simulation(policy="sS", review_period=4):
    """Run the full 4-tier simulation and return tier objects."""

    if policy == "sS":
        retailer    = SupplyChainTier("Retailer",    s=20, S=100, lead_time=2,
                                      initial_inventory=100, policy="sS")
        distributor = SupplyChainTier("Distributor", s=30, S=150, lead_time=3,
                                      initial_inventory=150, policy="sS")
        wholesaler  = SupplyChainTier("Wholesaler",  s=50, S=200, lead_time=4,
                                      initial_inventory=200, policy="sS")
        factory     = SupplyChainTier("Factory",     s=80, S=300, lead_time=5,
                                      initial_inventory=300, policy="sS")
    else:
        retailer    = SupplyChainTier("Retailer",    s=20, S=100, lead_time=2,
                                      initial_inventory=100, policy="fixed_period",
                                      review_period=review_period, order_up_to=100)
        distributor = SupplyChainTier("Distributor", s=30, S=150, lead_time=3,
                                      initial_inventory=150, policy="fixed_period",
                                      review_period=review_period, order_up_to=150)
        wholesaler  = SupplyChainTier("Wholesaler",  s=50, S=200, lead_time=4,
                                      initial_inventory=200, policy="fixed_period",
                                      review_period=review_period, order_up_to=200)
        factory     = SupplyChainTier("Factory",     s=80, S=300, lead_time=5,
                                      initial_inventory=300, policy="fixed_period",
                                      review_period=review_period, order_up_to=300)

    for week in range(NUM_PERIODS):
        demand            = customer_demand[week]
        retailer_order    = retailer.step(demand)
        distributor_order = distributor.step(retailer_order)
        wholesaler_order  = wholesaler.step(distributor_order)
        factory_order     = factory.step(wholesaler_order)

    return retailer, distributor, wholesaler, factory

if __name__ == "__main__":

    # --- Run both policies ---
    print("Running (s,S) policy...")
    r1, d1, w1, f1 = run_simulation(policy="sS")

    print("Running Fixed Period policy...")
    r2, d2, w2, f2 = run_simulation(policy="fixed_period", review_period=4)

    # --- Compare variance ratios ---
    base_variance = np.var(customer_demand)
    separator = "=" * 48

    print(f"\n{separator}")
    print(f"{'Tier':<15} {'(s,S) Ratio':>12} {'Fixed Period':>12}")
    print(f"{separator}")

    tiers_ss = [r1, d1, w1, f1]
    tiers_fp = [r2, d2, w2, f2]

    for t_ss, t_fp in zip(tiers_ss, tiers_fp):
        ratio_ss = np.var(t_ss.order_history) / base_variance
        ratio_fp = np.var(t_fp.order_history) / base_variance
        winner   = "✅ FP wins" if ratio_fp < ratio_ss else "✅ sS wins"
        print(f"{t_ss.name:<15} {ratio_ss:>10.2f}x {ratio_fp:>10.2f}x   {winner}")

    weeks = list(range(1, NUM_PERIODS + 1))
    results = pd.DataFrame({
        "Week"              : weeks,
        "Customer_Demand"   : list(customer_demand),
        "Retailer_Orders"   : r1.order_history,
        "Distributor_Orders": d1.order_history,
        "Wholesaler_Orders" : w1.order_history,
        "Factory_Orders"    : f1.order_history,
    })

    print("\n--- First 10 weeks (s,S) policy ---")
    print(results.head(10).round(1).to_string(index=False))

    # Chart
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    weeks_range = range(1, NUM_PERIODS + 1)

    axes[0].plot(weeks_range, customer_demand, label="Customer Demand",
                 color="steelblue", linewidth=1.5)
    axes[0].plot(weeks_range, f1.order_history, label="Factory Orders (s,S)",
                 color="red", linewidth=1.5)
    axes[0].set_title("(s,S) Policy — Factory vs Customer Demand", fontweight='bold')
    axes[0].set_ylabel("Units")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(weeks_range, customer_demand, label="Customer Demand",
                 color="steelblue", linewidth=1.5)
    axes[1].plot(weeks_range, f2.order_history, label="Factory Orders (Fixed Period)",
                 color="green", linewidth=1.5)
    axes[1].set_title("Fixed Period Policy — Factory vs Customer Demand", fontweight='bold')
    axes[1].set_ylabel("Units")
    axes[1].set_xlabel("Week")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("policy_comparison.png", bbox_inches='tight')
    print("\nChart saved as policy_comparison.png")