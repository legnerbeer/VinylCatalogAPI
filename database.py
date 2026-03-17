import os
import MySQLdb
import MySQLdb.cursors  # <--- Add this line explicitly!
from dotenv import load_dotenv  # Recommended for managing credentials

# Load variables from a .env file if it exists
try:
    load_dotenv('./.auth/.env')
except Exception as e:
    print(f"Error loading .env file: {e}")


def get_db():
    # Fetch credentials from environment variables
    db_user = os.environ.get("DB_USER")
    db_pass = os.environ.get("DB_PASSWORD")
    db_name = os.environ.get("DB_NAME")
    db_host = os.environ.get("DB_HOST", "localhost")

    # Debug check: This helps you see if the variables are actually loading
    print(f"Connecting to {db_name} as {db_user}...")

    con = MySQLdb.connect(
        host=db_host,
        user=db_user,
        passwd=db_pass,
        db=db_name,
        charset="utf8mb4",
        cursorclass=MySQLdb.cursors.DictCursor
    )
    con.autocommit = False
    return con


def init_db():
    """Run once to create all tables from schema.sql"""
    con = get_db()
    cursor = con.cursor()

    try:
        with open("schema.sql", "r") as f:
            # MySQLdb needs statements executed one by one
            schema_sql = f.read()
            statements = schema_sql.split(';')

            for statement in statements:
                if statement.strip():
                    cursor.execute(statement)

        con.commit()
        print("Database initialised successfully.")
    except Exception as e:
        con.rollback()
        print(f"Error during initialisation: {e}")
    finally:
        cursor.close()
        con.close()


if __name__ == "__main__":
    init_db()