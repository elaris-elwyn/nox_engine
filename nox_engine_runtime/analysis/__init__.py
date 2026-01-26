"""
NOX ENGINE - Post-Replay Outcome Evaluator

This module provides ICT-consistent trade evaluation AFTER replay.
It does NOT feed back into NOX decisions.

Architecture:
    NOX ENGINE (decision only)
            ↓
       nox_log.json
            ↓
    OUTCOME EVALUATOR (can look forward)
            ↓
    Model-wise Win Rate, R-multiples, Denial Accuracy

Key Rules:
    ⚠️ NOX NEVER sees TP/SL
    ⚠️ TP/SL exists ONLY for evaluation
    ✅ Liquidity-based SL (idea invalidation)
    ✅ Trailing TP (institutional behavior)
    ✅ Minimum 1:2 enforced
"""

from .outcome_evaluator import OutcomeEvaluator
from .model_performance import ModelPerformanceAnalyzer, analyze_performance
from .denial_accuracy import DenialAccuracyEvaluator

__all__ = [
    "OutcomeEvaluator",
    "ModelPerformanceAnalyzer",
    "analyze_performance",
    "DenialAccuracyEvaluator"
]
