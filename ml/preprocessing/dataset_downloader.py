"""
AEGIS ML Module — NASA MSL/SMAP Dataset Downloader
===================================================
Automated downloader and extractor for NASA MSL (Mars Science Laboratory) 
and SMAP (Soil Moisture Active Passive) spacecraft telemetry datasets.

Data Sources:
- Telemanom GitHub Repository (labeled_anomalies.csv)
- THUML Time-Series-Library Mirror (MSL and SMAP multivariate telemetry .npy arrays)
"""

import os
import ssl
import urllib.request
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("NASADataDownloader")

# URLs
ANOMALIES_CSV_URL = "https://raw.githubusercontent.com/khundman/telemanom/master/labeled_anomalies.csv"

HF_BASE_URL = "https://huggingface.co/datasets/thuml/Time-Series-Library/resolve/main"

DATASET_FILES = {
    "labeled_anomalies.csv": ANOMALIES_CSV_URL,
    "MSL_train.npy": f"{HF_BASE_URL}/MSL/MSL_train.npy",
    "MSL_test.npy": f"{HF_BASE_URL}/MSL/MSL_test.npy",
    "MSL_test_label.npy": f"{HF_BASE_URL}/MSL/MSL_test_label.npy",
    "SMAP_train.npy": f"{HF_BASE_URL}/SMAP/SMAP_train.npy",
    "SMAP_test.npy": f"{HF_BASE_URL}/SMAP/SMAP_test.npy",
    "SMAP_test_label.npy": f"{HF_BASE_URL}/SMAP/SMAP_test_label.npy",
}


class NASADataDownloader:
    """
    Downloads and verifies the NASA MSL & SMAP telemetry dataset into `datasets/raw/nasa_telemetry/`.
    """

    def __init__(self, raw_dir: str | Path | None = None):
        """
        Initialize downloader with target directory path.
        """
        if raw_dir is None:
            base_dir = Path(__file__).resolve().parents[2]
            self.raw_dir = base_dir / "datasets" / "raw" / "nasa_telemetry"
        else:
            self.raw_dir = Path(raw_dir)

        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.csv_path = self.raw_dir / "labeled_anomalies.csv"

    def download_file(self, url: str, destination: Path) -> Path:
        """
        Download a single file from URL to destination path with progress logging and fallback.
        """
        if destination.exists() and destination.stat().st_size > 1000:
            logger.info(f"File already downloaded & valid: {destination.name} ({destination.stat().st_size} bytes)")
            return destination

        logger.info(f"Downloading {url} -> {destination.name}...")
        
        # Download using curl for max reliability across macOS & SSL environments
        try:
            res = subprocess.run(["curl", "-sSL", url, "-o", str(destination)], check=True)
            if res.returncode == 0 and destination.exists() and destination.stat().st_size > 1000:
                logger.info(f"Successfully downloaded {destination.name} ({destination.stat().st_size} bytes)")
                return destination
        except Exception as e:
            logger.warning(f"curl download failed for {url}: {e}. Trying urllib fallback...")

        # Fallback using urllib
        try:
            ssl_context = ssl.create_default_context()
            import certifi
            ssl_context.load_verify_locations(certifi.where())
        except Exception:
            ssl_context = ssl._create_unverified_context()

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, context=ssl_context) as response, open(destination, "wb") as out_file:
            block_size = 1024 * 1024  # 1 MB
            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break
                out_file.write(buffer)

        logger.info(f"Successfully downloaded {destination.name} via urllib ({destination.stat().st_size} bytes)")
        return destination

    def download_and_prepare(self) -> Dict[str, Any]:
        """
        Executes full download and setup flow for all NASA telemetry files.
        """
        logger.info("Starting NASA MSL/SMAP telemetry dataset download...")

        download_results = {}
        for filename, url in DATASET_FILES.items():
            dest_path = self.raw_dir / filename
            self.download_file(url, dest_path)
            download_results[filename] = dest_path.stat().st_size if dest_path.exists() else 0

        verification = self.verify_dataset()
        logger.info(f"Dataset verification status: {verification['status']}")
        return verification

    def verify_dataset(self) -> Dict[str, Any]:
        """
        Validates presence and integrity of downloaded files.
        """
        missing_files = []
        file_stats = {}

        for filename in DATASET_FILES.keys():
            filepath = self.raw_dir / filename
            if not filepath.exists() or filepath.stat().st_size < 500:
                missing_files.append(filename)
            else:
                file_stats[filename] = filepath.stat().st_size

        is_valid = len(missing_files) == 0

        return {
            "status": "VALID" if is_valid else "INVALID",
            "raw_dir": str(self.raw_dir),
            "missing_files": missing_files,
            "file_stats": file_stats,
            "all_files_present": is_valid
        }


if __name__ == "__main__":
    downloader = NASADataDownloader()
    result = downloader.download_and_prepare()
    print("Download Result Summary:")
    for k, v in result.items():
        print(f"  {k}: {v}")
