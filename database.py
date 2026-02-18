import pandas as pd
from supabase import create_client, Client
from config import Config
from datetime import datetime

class DatabaseManager:
    """Supabaseの操作を管理するクラス"""
    def __init__(self):
        self.url = Config.SUPABASE_URL
        self.key = Config.SUPABASE_KEY
        if not self.url or not self.key:
            raise ValueError("Supabase URL or Key is missing in .env")
        self.client: Client = create_client(self.url, self.key)

    # --- 収集データの操作 ---
    def save_raw_data(self, data_list):
        count = 0
        for item in data_list:
            data = {
                "id": item['id'],
                "source": item['source'],
                "clinic_name": item.get('clinic_name', ''),
                "clinic_url": item.get('clinic_url', ''),
                "content": item['content']
            }
            try:
                self.client.table("raw_data").upsert(data).execute()
                count += 1
            except Exception as e:
                print(f"Error saving raw_data: {e}")
                continue
        return count

    def get_unprocessed_raw_data(self):
        try:
            response = self.client.table("raw_data") \
                .select("*") \
                .eq("is_processed", 0) \
                .order("collected_at", desc=True) \
                .execute()
            return pd.DataFrame(response.data)
        except Exception as e:
            print(f"Error fetching raw_data: {e}")
            return pd.DataFrame()

    def mark_raw_data_as_processed(self, raw_id):
        try:
            self.client.table("raw_data") \
                .update({"is_processed": 1}) \
                .eq("id", raw_id) \
                .execute()
        except Exception as e:
            print(f"Error updating raw_data: {e}")

    # --- 投稿データの操作 ---
    def save_post(self, original, generated, detail=None, mode="Thread", region="all", status='draft', tweet_id=None, reply_to_id=None, scheduled_at=None, source_raw_id=None):
        data = {
            "original_text": original,
            "generated_text": generated,
            "generated_detail": detail,
            "post_mode": mode,
            "region": region,
            "status": status,
            "tweet_id": tweet_id,
            "reply_to_id": reply_to_id,
            "scheduled_at": scheduled_at if scheduled_at else None, # Noneならnullになる
            "source_raw_id": source_raw_id
        }
        try:
            response = self.client.table("posts").insert(data).execute()
            # Supabaseはinsert時にデータを返す設定が必要(default)
            if response.data:
                return response.data[0]['id']
            return None
        except Exception as e:
            print(f"Error saving post: {e}")
            return None

    def update_post_content(self, post_id, generated_text, generated_detail):
        """生成されたテキストのみを更新する"""
        try:
            # 既存のステータスを変えずに更新する
            self.client.table("posts").update({
                "generated_text": generated_text,
                "generated_detail": generated_detail
            }).eq("id", post_id).execute()
            return True
        except Exception as e:
            print(f"Error updating post content: {e}")
            return False

    def load_all_posts_with_clinic(self):
        """
        Supabaseでの結合は少し複雑なため、
        簡単のため2回クエリを投げてPandasでマージするか、
        SupabaseのForeign Keyを利用してselectで取得する。
        ここではraw_dataのidがpostsのsource_raw_idに入っているので、
        select('*, raw_data(clinic_name)') のように書けるが、
        既存のコード互換性を保つためPandasでマージする方式をとる（レコード数が少ないと仮定）
        """
        try:
            # 全投稿取得
            posts_res = self.client.table("posts").select("*").order("created_at", desc=True).execute()
            posts_df = pd.DataFrame(posts_res.data)
            
            if posts_df.empty:
                return posts_df

            # 関連するraw_dataを取得するためのIDリスト
            raw_ids = posts_df['source_raw_id'].dropna().unique().tolist()
            
            if raw_ids:
                raw_res = self.client.table("raw_data").select("id, clinic_name").in_("id", raw_ids).execute()
                raw_df = pd.DataFrame(raw_res.data)
                
                # マージ (left join)
                if not raw_df.empty:
                    posts_df = pd.merge(posts_df, raw_df, left_on='source_raw_id', right_on='id', how='left', suffixes=('', '_raw'))
                    # clinic_nameカラムを確保
                    posts_df['source_clinic'] = posts_df['clinic_name']
                else:
                    posts_df['source_clinic'] = None
            else:
                posts_df['source_clinic'] = None

            posts_df['mgmt_code'] = posts_df['id'].apply(lambda x: f"#M{x:03d}")
            return posts_df
            
        except Exception as e:
            print(f"Error loading posts: {e}")
            return pd.DataFrame()

    def update_to_posted(self, post_id, tweet_id):
        try:
            # 現在時刻を取得 (ISO format)
            now_iso = datetime.now().isoformat()
            self.client.table("posts").update({
                "status": "posted",
                "tweet_id": tweet_id,
                # created_at は作成日時なので更新しない方が良いが、仕様に従うなら更新
                # 元コード: created_at = CURRENT_TIMESTAMP
                # ここでは「投稿日時」として扱うようなので更新する
                "created_at": now_iso 
            }).eq("id", post_id).execute()
        except Exception as e:
            print(f"Error updating post status: {e}")

    def get_pending_scheduled_posts(self, current_time_str):
        """
        指定された時刻を過ぎた予約を取得
        current_time_str: 'YYYY-MM-DD HH:MM:SS'
        """
        try:
            # Supabase (PostgreSQL) の timestamp と比較
            # lte: less than or equal
            response = self.client.table("posts") \
                .select("*") \
                .eq("status", "scheduled") \
                .lte("scheduled_at", current_time_str) \
                .execute()
            return pd.DataFrame(response.data)
        except Exception as e:
            print(f"Error getting scheduled posts: {e}")
            return pd.DataFrame()

    def delete_post(self, post_id):
        try:
            self.client.table("posts").delete().eq("id", post_id).execute()
        except Exception as e:
            print(f"Error deleting post: {e}")