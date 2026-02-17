import time
import schedule
from datetime import datetime
import os
from database import DatabaseManager
from x_service import XService
from config import Config

def check_and_post():
    """
    データベースをチェックし、予約時刻を過ぎているスレッド投稿を実行する
    Python側のローカル時刻を使用して比較を行う（タイムゾーン問題を回避）
    """
    db = DatabaseManager()
    x_service = XService()
    
    # 現在の日本時間を取得
    now = datetime.now()
    now_str = now.strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"[{now_str}] 予約投稿のチェック中...")
    
    # Python側の現在時刻を渡して、期限切れの予約を取得
    pending_posts = db.get_pending_scheduled_posts(now_str)
    
    if pending_posts.empty:
        return

    print(f"{len(pending_posts)}件の予約投稿が見つかりました。スレッド作成を開始します。")
    
    for _, row in pending_posts.iterrows():
        post_id = row['id']
        main_text = row['generated_text']
        detail_text = row['generated_detail']
        mgmt_code = f"#M{post_id:03d}"
        
        # 1. スレッドのパーツを組み立て
        thread_parts = [main_text]
        if detail_text and detail_text.strip():
            thread_parts.append(detail_text)
            
        fixed_reply = (
            "※出典：Googleレビューより要約\n"
            "※効果や経過には個人差があります\n\n"
            "詳細クリニック名はLINEで個別回答中\n"
            "https://lin.ee/VQKyxFJ\n"
            f"管理番号：{mgmt_code}"
        )
        thread_parts.append(fixed_reply)

        # 2. 連続投稿処理
        current_reply_id = None
        first_tweet_id = None
        all_success = True
        
        print(f"スレッド投稿開始: {mgmt_code}")
        
        for i, part in enumerate(thread_parts):
            if i > 0:
                time.sleep(2) # 連投ガード
                
            success, message, tweet_id = x_service.post_tweet(part, reply_to_id=current_reply_id)
            
            if success:
                if i == 0:
                    first_tweet_id = tweet_id
                current_reply_id = tweet_id
                print(f"  - Part {i+1} 成功")
            else:
                print(f"  - Part {i+1} 失敗: {message}")
                all_success = False
                break
        
        # 3. 状態の更新
        if all_success and first_tweet_id:
            db.update_to_posted(post_id, first_tweet_id)
            print(f"✅ スレッド全体を投稿完了: {mgmt_code}")
        else:
            print(f"⚠️ スレッド投稿が不完全です (ID: {post_id})")

def run_scheduler():
    """スケジューラーのメインループ"""
    import argparse
    import sys
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Run checks once and exit")
    args = parser.parse_args()

    # 起動時の時刻確認デバッグ
    startup_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print("\n" + "="*50)
    print("--- 🤖 ミラドライBot 予約投稿エンジン 起動 ---")
    print(f"現在時刻 (System Time): {startup_time}")
    
    if args.once:
        print("Mode: Run Once (Crow/Cloud)")
        check_and_post()
        print("Done.")
        return

    print("Mode: Continuous Loop (Local)")
    print("時刻設定が予約したい時間と合っているか確認してください。")
    print("="*50 + "\n")
    
    # 1分ごとにチェック
    schedule.every(1).minutes.do(check_and_post)
    
    # 起動時に最初のチェックを実行
    check_and_post()
    
    while True:
        try:
            schedule.run_pending()
        except Exception as e:
            print(f"スケジューラー実行エラー: {e}")
        time.sleep(1)

if __name__ == "__main__":
    run_scheduler()