"""
NOX ENGINE - Post-Replay Outcome Evaluator (v3.1.2 - Dynamic RR Architecture)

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

================================================================================
v3.1.2 KEY CHANGES (ENHANCED ANALYSIS SUITE)
================================================================================

PHASE 1 - ENTRY PERMISSION (NO RR CHECK):
    ✅ Just validate: time, liquidity, structure, PD array
    ✅ If gates pass → ENTER (no RR validation here)
    
PHASE 2 - RR PROMOTION (STATE MACHINE):
    OPEN → BREAKEVEN (1R) → TRAILING (2R) → RUNNER (3R) → EXITED
    ✅ RR is EARNED through price action, not predicted

MODEL-SPECIFIC SCORING:
    ✅ 2024_MENTORSHIP: time=15%, liquidity=30%, structure=30%, location=25%
    ✅ SILVER_BULLET: time=35%, liquidity=20%, structure=25%, location=20%

Key Rules:
    ⚠️ NOX NEVER sees TP/SL
    ⚠️ TP/SL exists ONLY for evaluation
    ✅ Liquidity-based SL (idea invalidation)
    ✅ Trailing TP (institutional behavior)
    ✅ RR earned, not predicted
"""

from .outcome_evaluator import (
    OutcomeEvaluator,
    TradeResult,
    TradeState,
    ModelScorer,
    ModelScore
)
from .model_performance import ModelPerformanceAnalyzer, analyze_performance
from .denial_accuracy import DenialAccuracyEvaluator

__all__ = [
    "OutcomeEvaluator",
    "TradeResult",
    "TradeState",
    "ModelScorer",
    "ModelScore",
    "ModelPerformanceAnalyzer",
    "analyze_performance",
    "DenialAccuracyEvaluator"
]
