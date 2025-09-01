import json
import shutil
from pathlib import Path
import psycopg2


class Observation:
    def __init__(self, *, data: dict, source_file: str = None):
        """
        Initialize an Observation.

        Args:
            data (dict): The JSON dictionary containing the observation metadata.
            source_file (str, optional): The file path of the JSON file (if loaded from disk).
        """
        self.data = data
        self.source_file = Path(source_file) if source_file else None
        self.validation_ok = False
        self.validation_error = None

    # -------------------------
    # Factory method
    # -------------------------
    @classmethod
    def from_file(cls, path: str):
        """Load an Observation from a JSON file."""
        with open(path, "r") as f:
            data = json.load(f)
        return cls(data=data, source_file=path)

    # -------------------------
    # Accessors
    # -------------------------
    def get_artifacts(self):
        return self.data.get("artifacts", [])

    def get_access_urls(self):
        return [a["access_url"] for a in self.get_artifacts()]

    # -------------------------
    # Validation
    # -------------------------
    def validate(self):
        """
        Validate the observation metadata against a simplified IVOA ObsCore model.
        """
        required_fields = [
            "obs_id",
            "s_ra",
            "s_dec",
            "em_min",
            "em_max",
            "t_min",
            "t_max",
        ]
        errors = []

        for f in required_fields:
            if f not in self.data:
                errors.append(f"Missing required field: {f}")

        # Numeric checks
        if "s_ra" in self.data and not (0.0 <= self.data["s_ra"] < 360.0):
            errors.append("s_ra must be in [0, 360).")

        if "s_dec" in self.data and not (-90.0 <= self.data["s_dec"] <= 90.0):
            errors.append("s_dec must be in [-90, 90].")

        if "em_min" in self.data and "em_max" in self.data:
            if self.data["em_min"] > self.data["em_max"]:
                errors.append("em_min must be <= em_max.")

        if "t_min" in self.data and "t_max" in self.data:
            if self.data["t_min"] > self.data["t_max"]:
                errors.append("t_min must be <= t_max.")

        if errors:
            self.validation_ok = False
            self.validation_error = "; ".join(errors)
            raise ValueError(self.validation_error)
        else:
            self.validation_ok = True
            self.validation_error = None

    # -------------------------
    # Error handling
    # -------------------------
    def annotate_error(self, error_message: str):
        """Write the error message inside the JSON file as `error` field."""
        self.data["error"] = error_message
        if self.source_file:
            with open(self.source_file, "w") as f:
                json.dump(self.data, f, indent=4)

    def move_file(self, target_dir: str):
        """Move the JSON file to a new directory."""
        if self.source_file:
            target = Path(target_dir) / self.source_file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(self.source_file), target)
            self.source_file = target

    # -------------------------
    # Database insertion
    # -------------------------
    def insert_into_db(self, conn):
        """
        Insert observation metadata and artifact references into PostgreSQL.
        """        
        cur = conn.cursor()

        # Insert into ivoa.obscore
        obs_fields = (
            "obs_id",
            "s_ra",
            "s_dec",
            "em_min",
            "em_max",
            "em_band",
            "t_min",
            "t_max",
            "obs_title",
            "target_name",
            "instrument_name",
            "facility_name",
            "obs_publisher_did",
            "obs_creator_name",
            "data_rights",
        )
        obs_values = tuple(self.data.get(f) for f in obs_fields)

        cur.execute(
            f"""
            INSERT INTO ivoa.obscore ({",".join(obs_fields)})
            VALUES ({",".join(['%s'] * len(obs_fields))})
            ON CONFLICT (obs_id) DO NOTHING;
            """,
            obs_values,
        )

        # Insert into ivoa.artifacts
        for artifact in self.get_artifacts():
            cur.execute(
                """
                INSERT INTO ivoa.artifacts (obs_id, product_id, artifact_id)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING;
                """,
                (
                    self.data.get("obs_id"),
                    artifact.get("product_id"),
                    artifact.get("artifact_id"),
                ),
            )
        cur.close()