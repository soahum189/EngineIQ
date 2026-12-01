from pathlib import Path

folders = [
    "configs",
    "data/raw",
    "data/processed",
    "src/engineiq/data",
    "src/engineiq/eda",
    "src/engineiq/models",
    "src/engineiq/training",
    "src/engineiq/evaluation",
    "tests/unit",
    "tests/integration",
    "results",
    "reports",
    "docs",
    "models_store",
    "notebooks",
]

for f in folders:
    Path(f).mkdir(parents=True, exist_ok=True)

# empty __init__.py files so Python treats these as packages
for pkg in [
    "src/engineiq",
    "src/engineiq/data",
    "src/engineiq/eda",
    "src/engineiq/models",
    "src/engineiq/training",
    "src/engineiq/evaluation",
]:
    (Path(pkg) / "__init__.py").touch()

print("Done. Folder structure created.")