from alc.evaluation.actual_baselines import run_all
from pathlib import Path

if __name__ == "__main__":
    run_all(Path("generated/timing_v8"))
