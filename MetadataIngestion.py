import psycopg2
from JSONParser import Observation


class MetadataIngestion:
    def __init__(self, db_config=None):
        """
        db_config: dict with keys host, dbname, user, password, port
        Example:
            {
                "host": "localhost",
                "dbname": "ska",
                "user": "skauser",
                "password": "secret",
                "port": 5432
            }
        """
        self.db_config = db_config or {
            "host": "localhost",
            "dbname": "postgres",
            "user": "postgres",
            "password": "postgres",
            "port": 5432
        }

    def ingest_metadata(self, obs: Observation):
        """
        Validate and insert metadata into the database.
        Raises an exception if validation or insertion fails.
        """
        try:
            conn = psycopg2.connect(**self.db_config)
            obs.insert_into_db(conn)
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            raise RuntimeError(f"DB insertion failed: {e}")
