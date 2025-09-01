import os
import time
import json
import shutil
from pathlib import Path

from JSONParser import Observation
from MetadataIngestion import MetadataIngestion
from DataDissemination import DataDissemination


class IngestorDaemon:
    def __init__(self, poll_interval=5):
        self.base_dirs = {
            "prepared": Path("./prepared"),
            "validated": Path("./validated"),
            "validation_failed": Path("./validation-failed"),
            "transferred": Path("./transferred"),
            "transferred_failed": Path("./transferred-failed"),
            "ingested": Path("./ingested"),
            "ingestion_failed": Path("./ingestion-failed"),
        }
        self.poll_interval = poll_interval
        for d in self.base_dirs.values():
            d.mkdir(parents=True, exist_ok=True)

    def run(self):
        print("🚀 IngestorDaemon started. Watching directories...")
        while True:
            try:
                self.handle_prepared()
                self.handle_validated()
                self.handle_transferred()
            except Exception as e:
                print(f"⚠️ Daemon caught error: {e}")
            time.sleep(self.poll_interval)

    def handle_prepared(self):
        for file in self.base_dirs["prepared"].glob("*.json"):
            with open(file, "r") as f:
                data = json.load(f)

            obs = Observation(data=data, source_file=file)
            obs.validate()
            if obs.validation_ok:
                target = self.base_dirs["validated"] / file.name
                shutil.move(str(file), target)
                print(f"✅ {file.name} validated and moved to ./validated")
            else:
                obs.annotate_error(obs.validation_error)
                target = self.base_dirs["validation_failed"] / file.name
                shutil.move(str(file), target)
                print(f"❌ {file.name} failed validation and moved to ./validation-failed")

    def handle_validated(self):
        for file in self.base_dirs["validated"].glob("*.json"):
            with open(file, "r") as f:
                data = json.load(f)

            obs = Observation(data=data, source_file=file)
            data_disseminator = DataDissemination()

            try:
                data_disseminator.transferData(obs)
                target = self.base_dirs["transferred"] / file.name
                shutil.move(str(file), target)
                print(f"📦 {file.name} transferred and moved to ./transferred")
            except Exception as e:
                obs.annotate_error(str(e))
                target = self.base_dirs["transferred_failed"] / file.name
                shutil.move(str(file), target)
                print(f"❌ {file.name} transfer failed and moved to ./transferred-failed")

    def handle_transferred(self):
        for file in self.base_dirs["transferred"].glob("*.json"):
            with open(file, "r") as f:
                data = json.load(f)

            obs = Observation(data=data, source_file=file)
            ingestion = MetadataIngestion()

            try:
                ingestion.ingest_metadata(obs)
                target = self.base_dirs["ingested"] / file.name
                shutil.move(str(file), target)
                print(f"🗄️ {file.name} metadata ingested and moved to ./ingested")
            except Exception as e:
                obs.annotate_error(str(e))
                target = self.base_dirs["ingestion_failed"] / file.name
                shutil.move(str(file), target)
                print(f"❌ {file.name} ingestion failed and moved to ./ingestion-failed")


if __name__ == "__main__":
    daemon = IngestorDaemon(poll_interval=5)
    daemon.run()
