import json
import os


class ModelEnforcer:
    """
    Model Priority Enforcer
    Ensures only ONE model can speak based on conditions
    MMXM never executes - it only provides context
    """
    
    def __init__(self, config_path=None):
        self.priority_order = [
            "2024_MENTORSHIP",
            "SILVER_BULLET",
            "VENOM",
            "UNICORN"
        ]
        
        self.constraints = {
            "SILVER_BULLET": {
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "fvg_present"],
                "time_restricted": True
            },
            "UNICORN": {
                "requires": ["liquidity_taken", "structure_shift", "breaker_present", "fvg_overlap"],
                "time_restricted": False
            },
            "VENOM": {
                "requires": ["range_defined", "range_swept", "reversal_confirmed"],
                "time_restricted": True
            },
            "2024_MENTORSHIP": {
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "pd_array_valid"],
                "time_restricted": True
            }
        }
        
        # Load from config if provided
        if config_path and os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = json.load(f)
                self.priority_order = config.get("priority_order", self.priority_order)
                self.constraints = config.get("constraints", self.constraints)

    def check_conditions(self, model, state):
        """Check if all conditions for a model are met"""
        if model not in self.constraints:
            return False
        
        requirements = self.constraints[model]["requires"]
        
        for req in requirements:
            if not state.get(req, False):
                return False
        
        # Check time restriction
        if self.constraints[model]["time_restricted"]:
            if not state.get("killzone_active", False):
                return False
        
        return True

    def evaluate(self, state):
        """
        Evaluate which model (if any) is allowed to act
        Returns the highest priority model that passes all checks
        """
        for model in self.priority_order:
            if self.check_conditions(model, state):
                return {
                    "model_selected": model,
                    "reason": f"All conditions met for {model}",
                    "conditions_checked": self.constraints[model]["requires"]
                }
        
        return {
            "model_selected": None,
            "reason": "No model conditions fully satisfied",
            "conditions_checked": []
        }

    def get_missing_conditions(self, model, state):
        """Get list of conditions not yet met for a model"""
        if model not in self.constraints:
            return []
        
        missing = []
        for req in self.constraints[model]["requires"]:
            if not state.get(req, False):
                missing.append(req)
        
        return missing
