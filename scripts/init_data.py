from pathlib import Path

DIRECTORIES = [
    "raw",
    "processed/frames",
    "processed/audio",
    "processed/transcripts",
    "queries",
    "metadata",
]


def initialize_data_directories():
    for directory in DIRECTORIES:
        path = Path("data") / directory
        path.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    initialize_data_directories()
    print("Data directories initialized successfully.")
