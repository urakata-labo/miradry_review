import tweepy
from config import Config

class XService:
    """X (Twitter) APIへの投稿を管理するクラス"""
    def __init__(self):
        self.enabled = all([
            Config.X_CONSUMER_KEY,
            Config.X_CONSUMER_SECRET,
            Config.X_ACCESS_TOKEN,
            Config.X_ACCESS_TOKEN_SECRET
        ])
        
        self.client = None
        if self.enabled:
            try:
                self.client = tweepy.Client(
                    consumer_key=Config.X_CONSUMER_KEY,
                    consumer_secret=Config.X_CONSUMER_SECRET,
                    access_token=Config.X_ACCESS_TOKEN,
                    access_token_secret=Config.X_ACCESS_TOKEN_SECRET
                )
            except Exception as e:
                print(f"X API Initialization Error: {e}")
                self.enabled = False

    def post_tweet(self, text, reply_to_id=None):
        """ツイートを投稿し、成功した場合はTweet IDを返す。リプライにも対応。"""
        if not self.enabled or not self.client:
            return False, "X APIのキーが設定されていないか、初期化に失敗しています。", None

        try:
            # in_reply_to_tweet_id を指定することでリプライになる
            response = self.client.create_tweet(
                text=text,
                in_reply_to_tweet_id=reply_to_id if reply_to_id else None
            )
            tweet_id = response.data['id']
            return True, "投稿に成功しました！", tweet_id
        except Exception as e:
            return False, f"X投稿エラー: {e}", None