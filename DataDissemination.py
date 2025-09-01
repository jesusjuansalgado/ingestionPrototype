class DataDissemination:
    def transferData(self, observation):
        """Mock transfer: just print info about artifacts."""
        for artifact in observation.get_artifacts():
            filename = artifact.get("access_url", "UNKNOWN").split("/")[-1]
            print(f"➡️ Here we move file '{filename}' to RSE")