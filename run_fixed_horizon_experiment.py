from pathlib import Path

from src.data_ingestion import load_csv_through_date
from src.model_training import ModelConfig, run_fixed_horizon_experiment, write_fixed_horizon_artifacts

SOURCE = Path("data/retail_pricing_demand_100k.csv")
OUTPUT = Path("experiments")


def main() -> None:
    source = load_csv_through_date(SOURCE, "2026-03-18", chunksize=10000)
    report = run_fixed_horizon_experiment(source, config=ModelConfig())
    model = report.pop("model")
    run_dir = write_fixed_horizon_artifacts(
        model,
        report,
        OUTPUT,
        config={"forecast_mode": "fixed_horizon", "forecast_origin": "2026-03-04", "forecast_days": 14, "model_config": ModelConfig().__dict__},
        dataset_path=SOURCE,
    )
    print(run_dir)


if __name__ == "__main__":
    main()
