"""Run the single first-candidate experiment on train and validation only."""
from pathlib import Path

import pandas as pd
from src.model_training import prepare_partitions, train_and_evaluate, write_experiment_artifacts

SOURCE = Path("data/retail_pricing_demand_100k.csv")
OUTPUT = Path("experiments")


def main() -> None:
    frame = pd.read_csv(SOURCE)
    train, validation = prepare_partitions(frame)
    model, results = train_and_evaluate(train, validation)
    run_dir = write_experiment_artifacts(model, results, SOURCE, OUTPUT)
    print(f"artifact_dir={run_dir}")
    print(pd.Series(results["validation"]).to_string())
    print(pd.DataFrame(results["comparators"]).T.to_string())
    print("top_permutation_features")
    print(pd.DataFrame(results["permutation_importance"]).head(10).to_string(index=False))


if __name__ == "__main__":
    main()
