# pyright: reportMissingImports=false
"""
STRATEGY GUARD - Pre-Modification Integrity Check

🔐 PURPOSE:
    Prevents silent modification of edge-defining logic.
    AI can suggest, but cannot silently alter strategy files.

🛑 LOCKED FILES:
    - FSM Engine
    - Confidence Decay
    - Model Enforcer
    - Structure/Liquidity/PD Array Engines
    - Trailing Logic
    - Model Definitions

✅ ALLOWED:
    - Analysis modules
    - Visualization
    - Results processing

Usage:
    from core.strategy_guard import verify_strategy_integrity
    verify_strategy_integrity()  # Call at top of main.py
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime


def hash_file(path: str) -> Optional[str]:
    """Generate SHA-256 hash of a file."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            h.update(f.read())
        return h.hexdigest()
    except FileNotFoundError:
        return None


def get_lock_file_path() -> Path:
    """Get path to STRATEGY_LOCK.json (in project root)."""
    # Navigate from core/ to project root
    current = Path(__file__).parent  # core/
    runtime = current.parent          # nox_engine_runtime/
    project_root = runtime.parent     # nox_engine/
    return project_root / "STRATEGY_LOCK.json"


def get_hashes_file_path() -> Path:
    """Get path to .strategy_hashes.json (in runtime dir)."""
    current = Path(__file__).parent  # core/
    runtime = current.parent          # nox_engine_runtime/
    return runtime / ".strategy_hashes.json"


def resolve_locked_file_path(relative_path: str) -> Path:
    """Resolve relative path from lock file to absolute path."""
    current = Path(__file__).parent  # core/
    runtime = current.parent          # nox_engine_runtime/
    project_root = runtime.parent     # nox_engine/
    
    # Check if file is in nox_engine_runtime or project root
    runtime_path = runtime / relative_path
    root_path = project_root / relative_path
    
    if runtime_path.exists():
        return runtime_path
    elif root_path.exists():
        return root_path
    else:
        # Default to runtime path for new files
        return runtime_path


def verify_strategy_integrity(strict: bool = True) -> Dict[str, Any]:
    """
    Verify that no locked strategy files have been modified.
    
    Args:
        strict: If True, raises RuntimeError on violation.
                If False, returns report without raising.
    
    Returns:
        Dict with verification results
    
    Raises:
        RuntimeError: If any locked file was modified (strict mode)
    """
    lock_path = get_lock_file_path()
    hashes_path = get_hashes_file_path()
    
    # Load lock manifest
    if not lock_path.exists():
        print("⚠️  STRATEGY_LOCK.json not found. Skipping integrity check.")
        return {"status": "skipped", "reason": "no_lock_file"}
    
    with open(lock_path, "r") as f:
        lock = json.load(f)
    
    locked_files = lock.get("locked_files", [])
    
    # Initialize hashes if first run
    if not hashes_path.exists():
        hashes = {}
        for relative_path in locked_files:
            full_path = resolve_locked_file_path(relative_path)
            file_hash = hash_file(str(full_path))
            if file_hash:
                hashes[relative_path] = file_hash
        
        hashes["_created"] = datetime.now().isoformat()
        hashes["_version"] = lock.get("version", "unknown")
        
        with open(hashes_path, "w") as f:
            json.dump(hashes, f, indent=2)
        
        print(f"🔐 Strategy hashes initialized ({len(hashes) - 2} files locked)")
        return {
            "status": "initialized",
            "files_locked": len(hashes) - 2,
            "version": lock.get("version")
        }
    
    # Load baseline hashes
    try:
        with open(hashes_path, "r") as f:
            baseline = json.load(f)
    except (json.JSONDecodeError, ValueError):
        # Corrupted hashes file - regenerate
        print("⚠️  Corrupted hashes file detected. Regenerating...")
        hashes_path.unlink()
        return verify_strategy_integrity(strict=strict)
    
    # Check each locked file
    violations = []
    verified = []
    missing = []
    
    for relative_path in locked_files:
        full_path = resolve_locked_file_path(relative_path)
        current_hash = hash_file(str(full_path))
        
        if current_hash is None:
            missing.append(relative_path)
            continue
        
        baseline_hash = baseline.get(relative_path)
        
        if baseline_hash is None:
            # New file added to lock list - add to baseline
            baseline[relative_path] = current_hash
            verified.append(relative_path)
        elif current_hash != baseline_hash:
            violations.append(relative_path)
        else:
            verified.append(relative_path)
    
    # Report results
    result = {
        "status": "violation" if violations else "ok",
        "verified": len(verified),
        "violations": violations,
        "missing": missing,
        "version": lock.get("version")
    }
    
    if violations:
        violation_msg = "\n".join([f"  - {f}" for f in violations])
        error_msg = (
            f"\n🚨 STRATEGY VIOLATION DETECTED 🚨\n"
            f"{'=' * 50}\n"
            f"The following locked files were modified:\n"
            f"{violation_msg}\n"
            f"{'=' * 50}\n"
            f"Lock Policy: {lock.get('lock_policy', 'NO_AUTOMATED_MODIFICATION')}\n"
            f"Owner: {lock.get('owner', 'unknown')}\n"
            f"\n⚠️  Manual approval required to proceed.\n"
            f"To approve changes, delete .strategy_hashes.json and re-run.\n"
        )
        
        if strict:
            raise RuntimeError(error_msg)
        else:
            print(error_msg)
    else:
        print(f"🔐 Strategy integrity verified ({len(verified)} files)")
    
    return result


def update_baseline_hashes():
    """
    Manually update baseline hashes after approved changes.
    
    ⚠️  Only call this after manual review of changes!
    """
    hashes_path = get_hashes_file_path()
    
    if hashes_path.exists():
        hashes_path.unlink()
        print("🔓 Baseline hashes cleared.")
    
    # Re-initialize
    result = verify_strategy_integrity(strict=False)
    print(f"🔐 New baseline created: {result}")


def check_performance_envelope(metrics: Dict[str, float]) -> Dict[str, Any]:
    """
    Check if performance metrics fall within acceptable envelope.
    
    Args:
        metrics: Dict with win_rate, avg_r, profit_factor, etc.
    
    Returns:
        Dict with pass/fail status and details
    """
    lock_path = get_lock_file_path()
    
    if not lock_path.exists():
        return {"status": "skipped", "reason": "no_lock_file"}
    
    with open(lock_path, "r") as f:
        lock = json.load(f)
    
    envelope = lock.get("acceptable_performance", {})
    
    results = {
        "status": "pass",
        "checks": {},
        "violations": []
    }
    
    for metric, (low, high) in envelope.items():
        value = metrics.get(metric)
        if value is None:
            results["checks"][metric] = {"status": "missing"}
            continue
        
        in_range = low <= value <= high
        results["checks"][metric] = {
            "value": value,
            "range": [low, high],
            "status": "pass" if in_range else "fail"
        }
        
        if not in_range:
            results["violations"].append(metric)
            results["status"] = "fail"
    
    return results


if __name__ == "__main__":
    import sys
    
    if "--regenerate" in sys.argv or "-r" in sys.argv:
        print("Regenerating strategy hashes...\n")
        update_baseline_hashes()
    else:
        # Manual verification
        print("Running strategy integrity check...\n")
        result = verify_strategy_integrity(strict=False)
        print(f"\nResult: {json.dumps(result, indent=2)}")
