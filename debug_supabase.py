from database import DatabaseManager
from config import Config

def test_insert():
    print("Testing Supabase Insert...")
    db = DatabaseManager()
    
    # ダミーデータ
    post_id = db.save_post(
        original="Test Original",
        generated="Test Generated",
        detail="Test Detail",
        mode="Short",
        region="tokyo",
        status="draft"
    )
    
    print(f"Returned Post ID: {post_id}")
    print(f"Type: {type(post_id)}")
    
    if post_id:
        print("Success! Cleaning up...")
        db.delete_post(post_id)
    else:
        print("Failed to get ID.")

if __name__ == "__main__":
    test_insert()
