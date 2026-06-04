"""Fulfillment Agent — budget-aware price comparison"""
import pandas as pd
import os

PRICES_CSV = os.path.join(os.path.dirname(__file__), "..", "data", "prices.csv")

PLATFORM_URLS = {
    "Amazon":   "https://www.amazon.in",
    "Flipkart": "https://www.flipkart.com",
    "Myntra":   "https://www.myntra.com",
    "Meesho":   "https://www.meesho.com",
    "Ajio":     "https://www.ajio.com",
}


class FulfillmentAgent:
    def __init__(self):
        self.name = "Fulfillment Agent"
        self.prices_df = pd.read_csv(PRICES_CSV)

    def get_prices(self, outfit_id, budget_min=0, budget_max=999999):
        rows = self.prices_df[self.prices_df["outfit_id"] == outfit_id]
        if rows.empty:
            return []
        platforms = []
        for _, row in rows.iterrows():
            p = int(row["price"])
            # Show only platform prices strictly within the chosen budget
            if budget_min <= p <= budget_max:
                platforms.append({
                    "platform": row["platform"],
                    "price":    p,
                    "url":      PLATFORM_URLS.get(row["platform"], "#"),
                })
        platforms.sort(key=lambda x: x["price"])
        return platforms

    def get_cheapest(self, platform_prices):
        return platform_prices[0] if platform_prices else None

    def enrich_outfits(self, outfits, budget_min=0, budget_max=999999):
        for outfit in outfits:
            prices   = self.get_prices(outfit["outfit_id"], budget_min, budget_max)
            cheapest = self.get_cheapest(prices)
            outfit["platform_prices"] = prices
            outfit["cheapest"]        = cheapest
        return outfits

    def get_agent_info(self):
        return {
            "agent": self.name,
            "role":  "Fetches budget-matched platform prices and highlights the best deal."
        }
