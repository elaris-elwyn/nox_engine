{
  "market_structure_spec": {
    "version": "1.0",
    "methodology": "ICT / SMC",
    "data_type": "OHLC",
    "time_zone": "UTC+5:30",
    "core_principle": "Structure is confirmed only after liquidity, displacement, and candle close at valid time."
  },

  "price_data": {
    "required_fields": ["open", "high", "low", "close", "timestamp"],
    "ohlc_rules": {
      "structure_break_requires_close": true,
      "wicks_are_liquidity_only": true
    }
  },

  "time_filters": {
    "killzones": {
      "london": {
        "start": "12:30",
        "end": "15:30"
      },
      "london_silver_bullet": {
        "start": "13:30",
        "end": "14:30"
      },
      "ny_am": {
        "start": "18:30",
        "end": "21:30"
      },
      "ny_am_silver_bullet": {
        "start": "19:30",
        "end": "20:30"
      },
      "ny_pm_silver_bullet": {
        "start": "22:30",
        "end": "23:30"
      }
    },
    "rules": {
      "structure_valid_only_in_killzone": true,
      "outside_killzone": "observe_only"
    }
  },

  "liquidity": {
    "types": {
      "buy_side": {
        "definition": "Resting liquidity above highs",
        "detection": "price_high_wick_or_close_above_reference_high"
      },
      "sell_side": {
        "definition": "Resting liquidity below lows",
        "detection": "price_low_wick_or_close_below_reference_low"
      }
    },
    "rules": {
      "liquidity_required_for_structure": true,
      "wick_or_close_valid_for_liquidity": true
    }
  },

  "displacement": {
    "definition": "Strong impulsive candle that breaks internal structure and leaves imbalance",
    "rules": {
      "must_follow_liquidity": true,
      "body_dominant": true,
      "slow_grind_invalid": true
    }
  },

  "inducement": {
    "definition": "Engineered pullback that encourages premature entries before true delivery",
    "creation_rules": {
      "formed_inside_price_leg": true,
      "exists_before_delivery": true
    },
    "validation_rules": {
      "must_be_swept": true,
      "wick_or_close_valid": true
    },
    "invalidation_rules": {
      "after_new_impulsive_leg": true
    }
  },

  "break_of_structure": {
    "bos": {
      "type": "continuation",
      "rules": {
        "trend_required": true,
        "inducement_swept": true,
        "displacement_required": true,
        "close_beyond_structure": true
      }
    },
    "minor_bos": {
      "definition": "Internal price extension without inducement sweep",
      "rules": {
        "does_not_update_structure": true,
        "used_to_define_new_leg": true
      }
    }
  },

  "change_of_character": {
    "choch": {
      "type": "potential_reversal",
      "rules": {
        "opposing_liquidity_swept": true,
        "displacement_against_trend": true,
        "close_beyond_opposite_structure": true,
        "entry_not_allowed": true
      }
    }
  },

  "trend_states": {
    "bullish": {
      "definition": "Confirmed Higher Highs and Higher Lows",
      "confirmation": {
        "higher_high": {
          "requires": [
            "inducement_sweep",
            "bos_up"
          ]
        },
        "higher_low": {
          "requires": [
            "inducement_sweep",
            "next_bos_up"
          ]
        }
      }
    },
    "bearish": {
      "definition": "Confirmed Lower Highs and Lower Lows",
      "confirmation": {
        "lower_low": {
          "requires": [
            "inducement_sweep",
            "bos_down"
          ]
        },
        "lower_high": {
          "requires": [
            "inducement_sweep",
            "next_bos_down"
          ]
        }
      }
    }
  },

  "structural_anchors": {
    "after_bullish_choch": {
      "structural_low": "last_bearish_lower_low"
    },
    "after_bearish_choch": {
      "structural_high": "last_bullish_higher_high"
    }
  },

  "inducement_after_bos": {
    "rules": {
      "old_inducement_invalid_after_strong_leg": true,
      "new_inducement_defined_within_latest_leg": true
    },
    "procedure": {
      "step_1": "detect_minor_bos",
      "step_2": "define_latest_price_leg",
      "step_3": "locate_valid_pullback",
      "step_4": "assign_new_inducement"
    }
  },

  "execution_permissions": {
    "allowed_only_if": [
      "killzone_active",
      "liquidity_swept",
      "structure_confirmed",
      "inducement_swept"
    ],
    "never_allowed_on": [
      "bos_only",
      "choch_only",
      "minor_bos"
    ]
  },

  "final_market_structure_loop": [
    "liquidity",
    "displacement",
    "bos_or_choch",
    "new_leg",
    "new_inducement",
    "pullback",
    "pd_array_entry",
    "target_opposing_liquidity"
  ],

  "core_philosophy": {
    "structure_is_confirmed_not_assumed": true,
    "time_is_permission": true,
    "liquidity_is_fuel": true,
    "price_delivers_only_after_engineering": true
  }
}
