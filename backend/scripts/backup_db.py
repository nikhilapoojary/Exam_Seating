import os
import subprocess
from datetime import datetime
from dotenv import load_dotenv

# Load config
load_dotenv()

def backup_database():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    backup_dir = os.path.join(base_dir, 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', '')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_name = os.getenv('DB_NAME', 'exam_seating')
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = os.path.join(backup_dir, f'{db_name}_backup_{timestamp}.sql')
    
    dump_cmd = ['mysqldump', '-u', db_user, f'-h{db_host}']
    if db_password:
        dump_cmd.append(f'-p{db_password}')
    dump_cmd.append(db_name)
    
    try:
        print(f"Creating backup for database '{db_name}'...")
        with open(backup_file, 'w') as f:
            subprocess.run(dump_cmd, stdout=f, check=True)
        print(f"Database successfully backed up to {backup_file}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error creating backup: mysqldump failed. Make sure it is installed and credentials are correct.")
        return False
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    backup_database()
