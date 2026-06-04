"""
Post-Purchase Agent
-------------------
Provides feedback messages and post-order guidance.
Simple rule-based logic for the college project scope.
"""


class PostPurchaseAgent:
    def __init__(self):
        self.name = "Post-Purchase Agent"

    def get_feedback_message(self, outfit_name, platform=None):
        """
        Returns a congratulatory message after an order is placed.
        """
        base = f"🎉 Great choice! Your order for '{outfit_name}' has been placed successfully."
        if platform:
            base += f" You'll be redirected to {platform} to complete the payment."
        base += " Enjoy your new outfit! 👗✨"
        return base

    def get_return_policy(self):
        return (
            "Our return policy allows returns within 7 days of delivery. "
            "Please ensure the outfit is unused and tags are intact."
        )

    def get_size_tip(self, predicted_size):
        tips = {
            "S":  "Since you're a size S, look for outfits with a slim or tailored fit.",
            "M":  "Size M fits most standard measurements — great for a versatile wardrobe.",
            "L":  "Size L offers a comfortable, relaxed fit. Great for layering!",
            "XL": "Size XL ensures maximum comfort — perfect for relaxed or festive wear.",
        }
        return tips.get(predicted_size, "Refer to the brand's size chart for the best fit.")

    def get_agent_info(self):
        return {
            "agent": self.name,
            "role":  "Delivers post-purchase feedback, return policy, and styling tips."
        }
