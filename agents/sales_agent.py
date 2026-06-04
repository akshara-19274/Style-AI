"""
Sales Agent
-----------
Handles user session management and input validation.
Acts as the entry point to the recommendation pipeline.
"""

class SalesAgent:
    def __init__(self):
        self.name = "Sales Agent"

    def process_input(self, gender, occasion, budget, profile):
        """
        Validate and organize user inputs for downstream agents.
        Returns a structured context dict or an error message.
        """
        errors = []

        valid_genders   = ["Male", "Female"]
        valid_occasions = ["Wedding", "Party", "Casual", "Office", "Festive"]
        valid_budgets   = ["Under 1500", "1500-3000", "Above 3000"]

        if gender not in valid_genders:
            errors.append(f"Invalid gender: {gender}")
        if occasion not in valid_occasions:
            errors.append(f"Invalid occasion: {occasion}")
        if budget not in valid_budgets:
            errors.append(f"Invalid budget: {budget}")

        if errors:
            return {"success": False, "errors": errors}

        # Derive numeric budget range
        if budget == "Under 1500":
            budget_min, budget_max = 0, 1499
        elif budget == "1500-3000":
            budget_min, budget_max = 1500, 3000
        else:
            budget_min, budget_max = 3001, 999999

        context = {
            "success":    True,
            "gender":     gender,
            "occasion":   occasion,
            "budget":     budget,
            "budget_min": budget_min,
            "budget_max": budget_max,
            "profile":    profile,
        }
        return context

    def get_agent_info(self):
        return {
            "agent": self.name,
            "role":  "Validates user inputs and organises the recommendation pipeline."
        }
