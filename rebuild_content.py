import time
import pandas as pd
from database import DatabaseManager
from ai_service import AIService

def rebuild_content():
    print("--- 🛠️ コンテンツ再構築スクリプト ---")
    
    db = DatabaseManager()
    ai = AIService()
    
    # 1. 全投稿を取得
    print("データベースから投稿を取得中...")
    df = db.load_all_posts_with_clinic()
    
    if df.empty:
        print("投稿が見つかりませんでした。")
        return

    # 2. 対象データを抽出 (generated_text が None または 空文字)
    #    かつ original_text があるもの
    targets = df[
        ((df['generated_text'].isnull()) | (df['generated_text'] == '')) &
        (df['original_text'].notnull()) &
        (df['original_text'] != '')
    ]
    
    if targets.empty:
        print("再生成が必要なデータはありませんでした。")
        return
        
    print(f"{len(targets)} 件のデータを再生成します。")
    print("-" * 30)

    success_count = 0
    
    for index, row in targets.iterrows():
        post_id = row['id']
        original = row['original_text']
        
        print(f"ID: {post_id} の処理中...")
        
        try:
            # 3. AI生成 (Short)
            print("  - Shortバージョン生成中...")
            short_text = ai.generate_post(original, "Short")
            
            # 判定不能などの場合はスキップするか、そのまま保存するか。
            # 今回は機械的に保存する。
            if "[REJECT]" in short_text:
                print("  - ⚠️ [REJECT]判定されました。このデータはスキップします。")
                continue
                
            # 4. AI生成 (Long - 詳細)
            #    元のロジックでは200文字以上の場合のみ詳細生成だが、
            #    復旧なので一律生成するか、条件に合わせるか。
            #    ここでは条件に合わせておく。
            detail_text = ""
            if len(original) >= 200:
                print("  - Longバージョン生成中...")
                detail_text = ai.generate_post(original, "Long")
            
            # 5. 更新保存
            print("  - データベース更新中...")
            if db.update_post_content(post_id, short_text, detail_text):
                print("  - ✅ 完了")
                success_count += 1
            else:
                print("  - ❌ 更新失敗")
            
        except Exception as e:
            print(f"  - ❌ エラー発生: {e}")
        
        # APIレートリミットへの配慮
        time.sleep(1)

    print("-" * 30)
    print(f"処理完了: 成功 {success_count} / 対象 {len(targets)}")

if __name__ == "__main__":
    rebuild_content()
