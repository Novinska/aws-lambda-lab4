import json
from pathlib import Path

output_dir = Path("test_files")
output_dir.mkdir(exist_ok=True)

data = [
    {"id": "1", "category": "A"},
    {"id": "2", "category": "B"},
    {"id": "3", "category": "A"}
]

for i in range(1, 6):
    path = output_dir / f"file-{i}.json"

    with path.open("w") as file:
        json.dump(data, file, indent=2)

    print(f"Created: {path}")