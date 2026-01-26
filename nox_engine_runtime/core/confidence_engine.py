class ConfidenceEngine:
    """
    Confidence Scoring Engine
    
    Stop thinking win/lose
    Start thinking clarity/alignment
    
    This does exactly what discretionary traders do subconsciously.
    Now it's measurable.
    """
    
    def __init__(self):
        self.weights = {
            "time_permission": 20,
            "external_liquidity_taken": 25,
            "structure_shift": 25,
            "pd_array_valid": 20,
            "model_selected": 10
        }
        
        self.thresholds = {
            "A+": 90,
            "A": 75,
            "B": 60,
            "C": 45,
            "SKIP": 0
        }

    def score(self, snapshot):
        """
        Calculate confidence score based on alignment
        
        Returns:
            dict with score, grade, and breakdown
        """
        score = 0
        breakdown = {}

        # TIME: Killzone permission
        if snapshot.get("time", {}).get("permission"):
            score += self.weights["time_permission"]
            breakdown["time_permission"] = self.weights["time_permission"]
        else:
            breakdown["time_permission"] = 0

        # LIQUIDITY: External taken
        liquidity = snapshot.get("liquidity", {})
        if liquidity.get("external_taken") or liquidity.get("EQH") or liquidity.get("EQL"):
            score += self.weights["external_liquidity_taken"]
            breakdown["external_liquidity_taken"] = self.weights["external_liquidity_taken"]
        else:
            breakdown["external_liquidity_taken"] = 0

        # STRUCTURE: BOS or CHoCH
        structure = snapshot.get("structure", {})
        if structure.get("event"):
            score += self.weights["structure_shift"]
            breakdown["structure_shift"] = self.weights["structure_shift"]
        else:
            breakdown["structure_shift"] = 0

        # PD ARRAY: Valid zone present
        pd_array = snapshot.get("pd_array", {})
        if pd_array.get("price_in_pd_array") or pd_array.get("latest_fvg"):
            score += self.weights["pd_array_valid"]
            breakdown["pd_array_valid"] = self.weights["pd_array_valid"]
        else:
            breakdown["pd_array_valid"] = 0

        # MODEL: Selected by enforcer
        if snapshot.get("model", {}).get("model_selected"):
            score += self.weights["model_selected"]
            breakdown["model_selected"] = self.weights["model_selected"]
        else:
            breakdown["model_selected"] = 0

        # Determine grade
        grade = "SKIP"
        for g, threshold in self.thresholds.items():
            if score >= threshold:
                grade = g
                break

        return {
            "score": score,
            "grade": grade,
            "breakdown": breakdown,
            "actionable": grade in ["A+", "A"]
        }

    def should_act(self, snapshot):
        """Simple boolean check - should we act on this setup?"""
        result = self.score(snapshot)
        return result["actionable"]

    def get_grade_meaning(self, grade):
        """Human-readable grade explanation"""
        meanings = {
            "A+": "Perfect alignment. All conditions met. High probability setup.",
            "A": "Strong alignment. Most conditions met. Valid setup.",
            "B": "Partial alignment. Some conditions missing. Caution advised.",
            "C": "Weak alignment. Many conditions missing. Not recommended.",
            "SKIP": "No alignment. Skip this setup entirely."
        }
        return meanings.get(grade, "Unknown grade")
