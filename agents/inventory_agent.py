"""
Inventory Agent — FILTER outfits to only those available in the predicted size.
Falls back gracefully if too few results.
"""


class InventoryAgent:
    def __init__(self):
        self.name = "Inventory Agent"

    def check_availability(self, outfits, predicted_size):
        annotated = []
        for outfit in outfits:
            sizes_raw  = str(outfit.get("available_sizes", ""))
            sizes_list = [s.strip() for s in sizes_raw.split("|") if s.strip()]
            outfit_copy = dict(outfit)
            outfit_copy["size_available"]       = predicted_size in sizes_list
            outfit_copy["available_sizes_list"] = sizes_list
            annotated.append(outfit_copy)

        # ── Primary: only outfits that HAVE the predicted size ────────────────
        have_size = [o for o in annotated if o["size_available"]]

        # ── Fallback: if fewer than 3 with exact size, return all sorted ──────
        if len(have_size) >= 1:
            return have_size
        else:
            # No outfits in predicted size — return all, sorted by size_available
            annotated.sort(key=lambda x: (0 if x["size_available"] else 1))
            return annotated

    def get_agent_info(self):
        return {
            "agent": self.name,
            "role":  "Filters recommendations to outfits available in the ML-predicted size."
        }
