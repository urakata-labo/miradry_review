import sqlite3
import requests
import os
from config import Config

def fix_names():
    print("--- 🛠️ クリニック名 診断・修復ツール ---")
    
    db_path = Config.DATABASE_NAME
    if not os.path.exists(db_path):
        print("❌ データベースが見つかりません。")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # クリニック名が不明なものを取得
    cursor.execute("SELECT id, content FROM raw_data WHERE clinic_name IS NULL OR clinic_name = '' OR clinic_name = 'Unknown Clinic'")
    rows = cursor.fetchall()

    if not rows:
        print("✅ 修復が必要なデータはありません。")
        conn.close()
        return

    print(f"不明なデータが {len(rows)} 件見つかりました。\n")
    api_key = Config.GOOGLE_MAPS_API_KEY

    for record_id, content in rows:
        place_id = record_id.split('_')[0]
        
        # IDが明らかに短い場合（Google Place IDは通常27文字程度）
        is_id_broken = len(place_id) < 20
        
        print("-" * 50)
        print(f"ID: {record_id}")
        print(f"本文（冒頭）: {content[:100]}...")
        
        if is_id_broken:
            print("⚠️ 判定: IDが破損しているため自動復元できません。")
        else:
            print("📡 判定: IDは正常そうです。自動復元を試みます...")
            # 自動復元試行
            url = "https://maps.googleapis.com/maps/api/place/details/json"
            res = requests.get(url, params={
                "place_id": place_id, "fields": "name", "key": api_key, "language": "ja"
            }).json()
            
            if res.get("status") == "OK":
                name = res["result"]["name"]
                print(f"✨ 自動取得に成功: {name}")
                cursor.execute("UPDATE raw_data SET clinic_name = ? WHERE id = ?", (name, record_id))
                conn.commit()
                continue
            else:
                print(f"❌ 自動取得失敗: {res.get('status')}")

        # 手動入力の案内
        print("\nこの口コミのクリニック名がわかる場合は入力してください。")
        print("（空欄のままEnterを押すとスキップします）")
        manual_name = input("クリニック名 > ").strip()
        
        if manual_name:
            cursor.execute("UPDATE raw_data SET clinic_name = ? WHERE id = ?", (manual_name, record_id))
            conn.commit()
            print(f"✅ '{manual_name}' として保存しました。")
        else:
            print("⏩ スキップしました。")

    conn.close()
    print("\n--- 🏁 すべての処理が終了しました ---")

if __name__ == "__main__":
    fix_names()