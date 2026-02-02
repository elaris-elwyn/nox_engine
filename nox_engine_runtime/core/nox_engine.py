from core.fsm_engine import FSMEngine, FSMState
from core.confidence_decay import ConfidenceDecay, DisplacementTracker
from core.range_tracker import RangeTracker


class NOXEngine:
    """
    NOX ENGINE - Core Processor
    
    Now with FSM + Confidence Decay + Range Tracking:
    
    ✅ Narrative control (MMXM)
    ✅ Time permission
    ✅ Liquidity intent
    ✅ Structural confirmation
    ✅ Location precision
    ✅ State discipline (FSM)
    ✅ Timing discipline (confidence decay)
    ✅ Range tracking (VENOM model support)
    
    This is no longer "a strategy".
    This is a market decision framework.
    
    ❌ No trade execution
    ❌ No PnL obsession
    ✅ Pure interpretation
    
    Modes:
    - fsm_mode="strict": Full FSM sequence required (EXECUTION_ALLOWED state)
    - fsm_mode="combined": FSM guides but base confidence can override
    - fsm_mode="legacy": Original behavior (no FSM gating)
    """
    
    def __init__(self, time_engine, liquidity_engine, structure_engine, 
                 pd_array_engine, model_enforcer, confidence_engine, logger,
                 fsm_mode="combined", range_minutes=90):
        self.time_engine = time_engine
        self.liquidity_engine = liquidity_engine
        self.structure_engine = structure_engine
        self.pd_array_engine = pd_array_engine
        self.model_enforcer = model_enforcer
        self.confidence_engine = confidence_engine
        self.logger = logger
        self.fsm_mode = fsm_mode
        
        # FSM and Confidence Decay
        strict_fsm = (fsm_mode == "strict")
        self.fsm = FSMEngine(strict_mode=strict_fsm)
        self.confidence_decay = ConfidenceDecay()
        self.displacement_tracker = DisplacementTracker()
        
        # Range Tracker for VENOM model
        self.range_tracker = RangeTracker(range_minutes=range_minutes)
        
        # Candle tracking
        self.candle_index = 0
        self.pd_array_touch_index = None

    def process(self, candle):
        """
        Process single candle through FSM-controlled hierarchy.
        
        FSM ensures:
        - Only one logical phase exists at a time
        - Steps cannot be skipped
        - Late / weak setups self-invalidate
        
        If ANY step fails → RESET to IDLE
        """
        
        self.candle_index += 1
        
        # Update displacement tracker
        self.displacement_tracker.update(candle)
        
        # GATE 1: TIME → permission
        time_state = self.time_engine.evaluate(candle["timestamp"])
        
        # GATE 2: LIQUIDITY → taken?
        self.liquidity_engine.update(candle)
        liquidity = self.liquidity_engine.evaluate()
        
        # GATE 3: STRUCTURE → shift?
        structure = self.structure_engine.evaluate(candle)
        
        # GATE 4: PD ARRAY → present?
        pd_array = self.pd_array_engine.evaluate(candle)
        
        # Check for displacement
        displacement = self.displacement_tracker.is_displacement(
            candle, 
            fvg_present=pd_array.get("latest_fvg") is not None
        )
        
        # Track PD array touch for decay
        if pd_array.get("in_pd_array") and self.pd_array_touch_index is None:
            self.pd_array_touch_index = self.candle_index
            self.confidence_decay.mark_pd_array_touch(
                self.candle_index,
                candle["timestamp"],
                pd_array.get("direction")
            )
        
        # Calculate decay-adjusted confidence
        decay_result = self.confidence_decay.evaluate_and_grade(
            self.candle_index,
            self.pd_array_touch_index
        )
        
        # Build FSM condition dict
        fsm_condition = {
            "time_active": time_state["permission"],
            "liquidity_targeted": liquidity.get("EQH") or liquidity.get("EQL") or len(self.liquidity_engine.highs) > 0,
            "liquidity_taken": liquidity.get("EQH") or liquidity.get("EQL"),
            "structure_shift": structure.get("event") is not None,
            "displacement": displacement.get("is_displacement", False),
            "pd_array": pd_array.get("in_pd_array", False),
            "confidence_ok": decay_result["is_valid"],
            "invalidate": decay_result.get("is_chasing", False)
        }
        
        # FSM TRANSITION
        fsm_state = self.fsm.transition(fsm_condition, candle["timestamp"])
        fsm_info = self.fsm.get_state_info()
        
        # Reset decay tracking if FSM reset
        if fsm_state == FSMState.IDLE:
            self.pd_array_touch_index = None
            self.confidence_decay.reset()
        
        # RANGE TRACKING (for VENOM model)
        range_state = self.range_tracker.update(candle, structure.get("event"))
        venom_conditions = self.range_tracker.get_venom_conditions()
        
        # GATE 5: MODEL ENFORCER → who can act?
        model_state = {
            "killzone_active": time_state["permission"],
            "liquidity_taken": liquidity.get("EQH") or liquidity.get("EQL"),
            "structure_shift": structure.get("event") is not None,
            "fvg_present": pd_array.get("latest_fvg") is not None,
            "pd_array_valid": pd_array.get("in_pd_array"),
            "breaker_present": pd_array.get("latest_ob") is not None or pd_array.get("latest_breaker") is not None,
            "fvg_overlap": pd_array.get("at_ce", False),
            # Displacement confirmation (required for SILVER_BULLET)
            "displacement_confirmed": displacement.get("is_displacement", False),
            # VENOM conditions from range tracker
            "range_defined": venom_conditions["range_defined"],
            "range_swept": venom_conditions["range_swept"],
            "reversal_confirmed": venom_conditions["reversal_confirmed"]
        }
        
        # v3.2.0: Pass time context for context-aware model selection
        # SILVER_BULLET only evaluated in its precision windows (10-11 AM, 2-3 PM NY)
        model_result = self.model_enforcer.evaluate(
            model_state, 
            trade_direction=structure.get("bias"),
            time_ctx=time_state
        )
        
        # GATE 6: CONFIDENCE SCORE (base + decay)
        snapshot_for_scoring = {
            "time": time_state,
            "liquidity": liquidity,
            "structure": structure,
            "pd_array": pd_array,
            "model": model_result
        }
        base_confidence = self.confidence_engine.score(snapshot_for_scoring)
        
        # Combine base confidence with decay
        final_confidence = {
            "base_score": base_confidence["score"],
            "base_grade": base_confidence["grade"],
            "decay_score": decay_result["score"],
            "decay_grade": decay_result["grade"],
            "delay_candles": decay_result["delay_candles"],
            "is_chasing": decay_result["is_chasing"],
            "combined_actionable": base_confidence["actionable"] and decay_result["is_valid"]
        }
        
        # GATE 7: FINAL DECISION (mode-dependent)
        decision = "NO_TRADE"
        decision_reason = "Waiting"
        
        if self.fsm_mode == "strict":
            # STRICT MODE: Full FSM sequence required
            # 1. FSM STATE == EXECUTION_ALLOWED
            # 2. AND Confidence Grade ≥ A
            # 3. AND Delay ≤ allowed candles
            if self.fsm.is_execution_allowed():
                if final_confidence["combined_actionable"]:
                    decision = "TRADE_ALLOWED"
                    decision_reason = "FSM + Confidence aligned (strict)"
                else:
                    decision_reason = f"FSM ready but confidence failed ({decay_result['reason']})"
            else:
                decision_reason = f"FSM state: {fsm_state.value} (progress: {fsm_info['progress']}%)"
        
        elif self.fsm_mode == "combined":
            # COMBINED MODE: FSM guides, high base confidence can pass
            # Option A: Full FSM sequence completed
            if self.fsm.is_execution_allowed() and final_confidence["combined_actionable"]:
                decision = "TRADE_ALLOWED"
                decision_reason = "Full FSM sequence + confidence aligned"
            # Option B: FSM at least past structure shift + high base confidence
            elif (fsm_info["progress"] >= 50 and 
                  base_confidence["actionable"] and 
                  not decay_result["is_chasing"]):
                decision = "TRADE_ALLOWED"
                decision_reason = f"FSM progress {fsm_info['progress']}% + base confidence A"
            else:
                decision_reason = f"FSM state: {fsm_state.value} ({fsm_info['progress']}%), base: {base_confidence['grade']}"
        
        else:  # legacy mode
            # LEGACY MODE: Original behavior with model enforcement
            # Requires: time permission + structure shift + confidence + valid model
            if (base_confidence["actionable"] and 
                time_state["permission"] and 
                structure.get("event") and
                model_result.get("model_selected") is not None):  # MUST have a valid model
                decision = "TRADE_ALLOWED"
                decision_reason = f"Legacy mode: {model_result['model_selected']} confirmed"
            else:
                if model_result.get("model_selected") is None:
                    decision_reason = f"Waiting (no model - base: {base_confidence['grade']})"
                else:
                    decision_reason = f"Waiting (base: {base_confidence['grade']})"
        
        # ═══════════════════════════════════════════════════════════════════════════
        # FINAL DECISION (mode-dependent)
        # ═══════════════════════════════════════════════════════════════════════════
        decision = "NO_TRADE"
        decision_reason = "Waiting"
        
        if self.fsm_mode == "strict":
            # STRICT MODE: Full FSM sequence required
            # 1. FSM STATE == EXECUTION_ALLOWED
            # 2. AND Confidence Grade ≥ A
            # 3. AND Delay ≤ allowed candles
            if self.fsm.is_execution_allowed():
                if final_confidence["combined_actionable"]:
                    decision = "TRADE_ALLOWED"
                    decision_reason = "FSM + Confidence aligned (strict)"
                else:
                    decision_reason = f"FSM ready but confidence failed ({decay_result['reason']})"
            else:
                decision_reason = f"FSM state: {fsm_state.value} (progress: {fsm_info['progress']}%)"
        
        elif self.fsm_mode == "combined":
            # COMBINED MODE: FSM guides, high base confidence can pass
            # Option A: Full FSM sequence completed
            if self.fsm.is_execution_allowed() and final_confidence["combined_actionable"]:
                decision = "TRADE_ALLOWED"
                decision_reason = "Full FSM sequence + confidence aligned"
            # Option B: FSM at least past structure shift + high base confidence
            elif (fsm_info["progress"] >= 50 and 
                  base_confidence["actionable"] and 
                  not decay_result["is_chasing"]):
                decision = "TRADE_ALLOWED"
                decision_reason = f"FSM progress {fsm_info['progress']}% + base confidence A"
            else:
                decision_reason = f"FSM state: {fsm_state.value} ({fsm_info['progress']}%), base: {base_confidence['grade']}"
        
        else:  # legacy mode
            # LEGACY MODE: Original behavior with model enforcement
            # Requires: time permission + structure shift + confidence + valid model
            if (base_confidence["actionable"] and 
                time_state["permission"] and 
                structure.get("event") and
                model_result.get("model_selected") is not None):  # MUST have a valid model
                decision = "TRADE_ALLOWED"
                decision_reason = f"Legacy mode: {model_result['model_selected']} confirmed"
            else:
                if model_result.get("model_selected") is None:
                    decision_reason = f"Waiting (no model - base: {base_confidence['grade']})"
                else:
                    decision_reason = f"Waiting (base: {base_confidence['grade']})"
        
        # Build final snapshot
        snapshot = {
            "timestamp": candle["timestamp"].isoformat(),
            "candle_index": self.candle_index,
            "price": {
                "open": candle["open"],
                "high": candle["high"],
                "low": candle["low"],
                "close": candle["close"]
            },
            "time": time_state,
            "liquidity": liquidity,
            "structure": structure,
            "pd_array": {
                "active_count": pd_array.get("active_pd_arrays", 0),
                "in_pd_array": pd_array.get("in_pd_array", False),
                "type": pd_array.get("type"),
                "direction": pd_array.get("direction"),
                "at_ce": pd_array.get("at_ce", False),
                "latest_fvg": pd_array.get("latest_fvg"),
                "latest_ob": pd_array.get("latest_ob"),
                "latest_breaker": pd_array.get("latest_breaker"),
                "latest_bpr": pd_array.get("latest_bpr"),
                "latest_rejection": pd_array.get("latest_rejection")
            },
            "displacement": displacement,
            "fsm": {
                "state": fsm_state.value,
                "progress": fsm_info["progress"],
                "candles_in_state": fsm_info["candles_in_state"]
            },
            "model": model_result,
            "model_state": model_state,
            "venom_conditions": venom_conditions,
            "confidence": final_confidence,
            "decay": {
                "score": decay_result["score"],
                "grade": decay_result["grade"],
                "delay": decay_result["delay_candles"],
                "reason": decay_result["reason"]
            },
            "decision": decision,
            "decision_reason": decision_reason
        }

        self.logger.log(snapshot)
        
        return snapshot
