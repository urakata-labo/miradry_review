import sqlite3
import requests
import os
from config import Config

def recover_names():
    print("--- 🔍 クリニック名の復元処理を開始します (強化版) ---")
    
    db_path = Config.DATABASE_NAME
    if not os.path.exists(db_path):
        print(f"❌ エラー: データベースファイル {db_path} が見つかりません。")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # クリニック名が空、または 'Unknown Clinic' になっているものを対象にする
    cursor.execute("SELECT id, content FROM raw_data WHERE clinic_name IS NULL OR clinic_name = '' OR clinic_name = 'Unknown Clinic'")
    rows = cursor.fetchall()

    if not rows:
        print("✅ すべてのデータにクリニック名が入っています。")
        conn.close()
        return

    print(f"対象データ: {len(rows)} 件")
    api_key = Config.GOOGLE_MAPS_API_KEY
    
    if not api_key:
        print("❌ エラー: config.py または .env に GOOGLE_MAPS_API_KEY が設定されていません。")
        conn.close()
        return

    name_cache = {}
    success_count = 0
    fail_count = 0

    for record_id, content in rows:
        # IDの形式をチェック
        parts = record_id.split('_')
        if len(parts) < 2:
            print(f"⚠️ スキップ: ID形式が不正です (ID: {record_id[:15]}...)。手動入力データの可能性があります。")
            fail_count += 1
            continue

        place_id = parts[0]

        # キャッシュにない場合のみAPIを叩く
        if place_id not in name_cache:
            url = "https://maps.googleapis.com/maps/api/place/details/json"
            try:
                res = requests.get(url, params={
                    "place_id": place_id,
                    "fields": "name,url",
                    "key": api_key,
                    "language": "ja"
                })
                result_json = res.json()
                
                if result_json.get("status") == "OK":
                    data = result_json.get("result", {})
                    name_cache[place_id] = (data.get("name"), data.get("url"))
                else:
                    status = result_json.get("status")
                    print(f"❌ APIエラー ({place_id}): {status}")
                    name_cache[place_id] = (None, None)
            except Exception as e:
                print(f"❌ 通信エラー ({place_id}): {e}")
                continue

        clinic_name, clinic_url = name_cache.get(place_id, (None, None))

        if clinic_name:
            cursor.execute(
                "UPDATE raw_data SET clinic_name = ?, clinic_url = ? WHERE id = ?",
                (clinic_name, clinic_url, record_id)
            )
            success_count += 1
            print(f"✅ 復元完了: {clinic_name}")
        else:
            fail_count += 1

    conn.commit()
    conn.close()
    
    print("\n--- 🏁 実行結果概要 ---")
    print(f"成功: {success_count} 件")
    print(f"失敗/スキップ: {fail_count} 件")
    print("----------------------")
    print("※ 失敗したものは、手動で入力したネタか、GoogleからPlace IDが削除された施設の可能性があります。")

if __name__ == "__main__":
    recover_names()