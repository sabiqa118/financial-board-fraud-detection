from pathlib import Path
import pandas as pd
from train import prepare, FEATURE_COLS, TARGET, TEST_PATH

out = Path(__file__).resolve().parents[1] / "sample" / "sample_transactions.csv"
out.parent.mkdir(exist_ok=True)

print("Preparing data...")
df = prepare(TEST_PATH)

# Take a 10% random sample
sample = df[FEATURE_COLS + [TARGET]].sample(frac=0.1, random_state=42)

sample.to_csv(out, index=False)
print(sample.shape, f"fraud rate {sample[TARGET].mean():.3%}")