"""
Recommendation Agent — STRICT budget + gender + occasion filtering
"""

import pandas as pd
import os

OUTFITS_CSV = os.path.join(os.path.dirname(__file__), "..", "data", "outfits.csv")


class RecommendationAgent:
    def __init__(self):
        self.name = "Recommendation Agent"
        self.df = pd.read_csv(OUTFITS_CSV)

    def get_recommendations(self, gender, occasion, budget_min, budget_max, limit=20):
        df = self.df.copy()

        # ── Primary filter: strict match on gender + occasion + price range ──────
        filtered = df[
            (df["gender"].str.lower()   == gender.lower()) &
            (df["occasion"].str.lower() == occasion.lower()) &
            (df["price"].astype(int)    >= budget_min) &
            (df["price"].astype(int)    <= budget_max)
        ]

        return filtered.head(limit).to_dict(orient="records")

    def get_agent_info(self):
        return {
            "agent": self.name,
            "role":  "Strictly filters outfits by gender, occasion, and budget range."
        }
