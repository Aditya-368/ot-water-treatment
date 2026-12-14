"""Deterministic, bounded *simulation-only* process excursion for Stage 3.

No equipment is connected to the educational PLC. The scenario perturbs only
simulated chlorine telemetry; the normal physics resumes automatically.
"""

CYCLE_SECONDS = 240
START_SECONDS = 35
END_SECONDS = 85
SIMULATED_CHLORINE_RAW = 350  # 3.50 mg/L; alarm threshold is 3.00 mg/L


def simulated_chlorine(raw_chlorine: int, uptime_seconds: int) -> int:
    """Return modeled chlorine reading, including a periodic alarm excursion."""
    phase = uptime_seconds % CYCLE_SECONDS
    if START_SECONDS <= phase < END_SECONDS:
        return SIMULATED_CHLORINE_RAW
    return raw_chlorine
