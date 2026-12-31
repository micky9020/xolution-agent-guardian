"""Optional embedded TrajectDB bridge. Requires the private official SDK/source.
No mock, network access, credentials, billing or falling back to another DB.
"""
import argparse,json
from pathlib import Path

def query_local(db_path, sql):
    # Official docs: trajectdb.open(path) and db.query(sql).
    # The actual returned result structure must be inspected with the real SDK.
    if not Path(db_path).is_file():
        raise FileNotFoundError("Provide an existing authorized .tdb file")
    if not sql.lstrip().upper().startswith("SELECT ") or ";" in sql:
        raise ValueError("Use a single read-only SELECT")
    import trajectdb
    with trajectdb.open(db_path) as db:
        return db.query(sql)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db");p.add_argument("--query",default="SELECT * FROM spans LIMIT 5")
    a=p.parse_args()
    print(query_local(a.db,a.query))
