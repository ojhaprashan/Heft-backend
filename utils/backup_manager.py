"""
Backup Manager Utility
Handles MongoDB database backup and restoration operations
"""

import os
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "inventory_system")
BACKUP_BASE_DIR = Path("backups")


class BackupManager:
    """Handles MongoDB backup and restoration"""

    def __init__(self):
        """Initialize the backup manager"""
        self.mongo_url = MONGO_URL
        self.database_name = DATABASE_NAME
        self.backup_dir = BACKUP_BASE_DIR
        self.backup_dir.mkdir(exist_ok=True)

    def _get_mongo_client(self):
        """Get MongoDB client connection"""
        return MongoClient(self.mongo_url)

    def _export_collections_to_json(self, output_dir: Path) -> None:
        """
        Export all collections from MongoDB to JSON files
        
        Args:
            output_dir: Directory to save JSON files
        """
        client = self._get_mongo_client()
        try:
            db = client[self.database_name]
            collections = db.list_collection_names()
            
            for collection_name in collections:
                collection = db[collection_name]
                documents = list(collection.find({}))
                
                # Convert ObjectId to string for JSON serialization
                for doc in documents:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                
                # Save to JSON file
                file_path = output_dir / f"{collection_name}.json"
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(documents, f, indent=2, default=str)
                    
        finally:
            client.close()

    def create_backup(self) -> str:
        """
        Create a backup of the database and return the file path
        
        Returns:
            str: Path to the created backup zip file
        """
        # Create backup directory with timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_name = f"heft-db-backup-{timestamp}"
        backup_data_dir = self.backup_dir / backup_name
        backup_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Export collections to JSON
        self._export_collections_to_json(backup_data_dir)
        
        # Create zip archive
        zip_path = self.backup_dir / f"{backup_name}.zip"
        shutil.make_archive(str(zip_path.with_suffix("")), "zip", backup_data_dir)
        
        # Remove temporary directory
        shutil.rmtree(backup_data_dir)
        
        return str(zip_path)

    def create_backup_bytes(self) -> tuple:
        """
        Create a backup and return it as bytes for streaming download
        
        Returns:
            tuple: (backup_bytes, filename)
        """
        zip_path = self.create_backup()
        
        try:
            with open(zip_path, "rb") as f:
                backup_bytes = f.read()
            
            filename = Path(zip_path).name
            return backup_bytes, filename
        finally:
            # Delete temporary zip after reading
            if os.path.exists(zip_path):
                os.remove(zip_path)

    def cleanup_old_backups(self, days_to_keep: int = 7) -> None:
        """
        Remove backups older than specified days
        
        Args:
            days_to_keep: Number of days of backups to keep (default: 7)
        """
        now = datetime.now()
        
        for backup_file in self.backup_dir.glob("heft-db-backup-*.zip"):
            file_age = (now - datetime.fromtimestamp(backup_file.stat().st_mtime)).days
            
            if file_age > days_to_keep:
                try:
                    backup_file.unlink()
                    print(f"Deleted old backup: {backup_file.name}")
                except Exception as e:
                    print(f"Error deleting backup {backup_file.name}: {e}")

    def restore_backup(self, backup_path: str) -> bool:
        """
        Restore database from a backup zip file
        
        Args:
            backup_path: Path to the backup zip file
            
        Returns:
            bool: True if restoration successful, False otherwise
        """
        try:
            # Extract zip
            temp_extract_dir = self.backup_dir / "temp_restore"
            temp_extract_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(backup_path, "r") as zip_ref:
                zip_ref.extractall(temp_extract_dir)
            
            # Import JSON files back to MongoDB
            client = self._get_mongo_client()
            try:
                db = client[self.database_name]
                
                for json_file in temp_extract_dir.glob("**/*.json"):
                    collection_name = json_file.stem
                    
                    with open(json_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    
                    collection = db[collection_name]
                    
                    # Clear existing data and insert backup data
                    collection.delete_many({})
                    if data:
                        collection.insert_many(data)
                
                return True
            finally:
                client.close()
                
        except Exception as e:
            print(f"Error restoring backup: {e}")
            return False
        finally:
            # Cleanup temp extraction directory
            if temp_extract_dir.exists():
                shutil.rmtree(temp_extract_dir)


# Singleton instance
backup_manager = BackupManager()
