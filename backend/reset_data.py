"""
Reset script to clean all embeddings and documents.
Useful for starting fresh with new PDF processing pipeline.
"""
from sqlalchemy import create_engine, text
from qdrant_client import QdrantClient
from app.core.config import get_settings

settings = get_settings()

def reset_database():
    """Delete all data from database."""
    print("🗑️  Cleaning database tables...")
    
    engine = create_engine(settings.database_url)
    
    with engine.connect() as conn:
        try:
            # Delete in order to respect foreign key constraints
            conn.execute(text("DELETE FROM chat_messages"))
            conn.execute(text("DELETE FROM chat_sessions"))
            conn.execute(text("DELETE FROM documents"))
            conn.execute(text("DELETE FROM users"))
            conn.commit()
            print("✅ Database cleaned (Users, Sessions, Messages, and Documents)!")
        except Exception as e:
            print(f"❌ Database cleanup failed: {e}")
            # Try a simple delete if specific tables fail
            try:
                conn.execute(text("DELETE FROM documents"))
                conn.commit()
                print("✅ At least documents were cleaned.")
            except:
                pass
            raise

def reset_files():
    """Delete all uploaded files."""
    print("🗑️  Cleaning uploaded files...")
    import shutil
    import os
    
    upload_dir = "data/uploads"
    if os.path.exists(upload_dir):
        for filename in os.listdir(upload_dir):
            file_path = os.path.join(upload_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.set_dir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f'❌ Failed to delete {file_path}. Reason: {e}')
        print("✅ Uploads directory cleaned!")
    else:
        print("ℹ️  Uploads directory does not exist.")

def reset_qdrant():
    """Delete and recreate Qdrant collection."""
    print("🗑️  Cleaning Qdrant...")
    
    try:
        client = QdrantClient(host="qdrant", port=6333)
        
        # Collection name from settings
        collection_name = "documents_openai"
        
        # Check if collection exists
        collections = client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if collection_name in collection_names:
            # Delete the collection
            client.delete_collection(collection_name)
            print(f"✅ Deleted collection: {collection_name}")
        else:
            print(f"ℹ️  Collection {collection_name} does not exist")
        
        print("✅ Qdrant cleaned! Collection will be recreated on first document upload.")
        
    except Exception as e:
        print(f"❌ Qdrant cleanup failed: {e}")
        raise

def reset_all():
    """Reset database, Qdrant and files."""
    print("🔄 Starting full reset...\n")
    
    reset_database()
    print()
    reset_qdrant()
    print()
    reset_files()
    
    print("\n✅ Reset complete! You can now upload documents with the new pipeline.")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--db-only":
            reset_database()
        elif sys.argv[1] == "--qdrant-only":
            reset_qdrant()
        else:
            print("Usage: python reset_data.py [--db-only|--qdrant-only]")
    else:
        # Full reset
        reset_all()
