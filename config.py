import os
from dotenv import load_dotenv

# .envファイルを読み込む
load_dotenv()

# Streamlit Cloudなどの秘匿情報(st.secrets)を環境変数にマッピング
# これにより、os.getenv() で統一的にアクセス可能にする
try:
    import streamlit as st
    if hasattr(st, "secrets"):
        # st.secrets は dict-like オブジェクト
        # キーが環境変数名と一致していると仮定してロード
        for key, value in st.secrets.items():
            # すでに環境変数がセットされている場合（ローカルの.envなど）は上書きしない、
            # あるいはCloud優先なら上書きする。ここではCloud優先とする。
            os.environ[key] = str(value)
except Exception:
    pass # Streamlit以外で実行時などは無視

class Config:
    """アプリケーション全体の設定を管理するクラス"""
    PAGE_TITLE = "Miradry Bot Admin"
    PAGE_ICON = "🤖"
    DATABASE_NAME = "miradry_bot.db"
    
    # 配信エリア設定
    REGIONS = ["tokyo", "osaka", "all"]
    
    # 投稿モード設定
    POST_MODES = ["Short (140字以内)", "Long (詳細レポート)"]
    
    # xAI (Grok) 設定
    XAI_API_KEY = os.getenv("XAI_API_KEY")
    XAI_BASE_URL = "https://api.x.ai/v1"
    XAI_MODEL = "grok-3"

    # X (Twitter) API設定
    X_CONSUMER_KEY = os.getenv("X_CONSUMER_KEY")
    X_CONSUMER_SECRET = os.getenv("X_CONSUMER_SECRET")
    X_ACCESS_TOKEN = os.getenv("X_ACCESS_TOKEN")
    X_ACCESS_TOKEN_SECRET = os.getenv("X_ACCESS_TOKEN_SECRET")

    # Google Maps API設定 (ここを追加)
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

    # Supabase設定
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")

    # アプリ認証パスワード
    APP_PASSWORD = os.getenv("APP_PASSWORD")

    @classmethod
    def debug_print_keys(cls):
        """どのキーが読み込めていないかターミナルに表示する"""
        keys = {
            "XAI_API_KEY": cls.XAI_API_KEY,
            "X_CONSUMER_KEY": cls.X_CONSUMER_KEY,
            "X_CONSUMER_SECRET": cls.X_CONSUMER_SECRET,
            "X_ACCESS_TOKEN": cls.X_ACCESS_TOKEN,
            "X_ACCESS_TOKEN_SECRET": cls.X_ACCESS_TOKEN_SECRET,
            "GOOGLE_MAPS_API_KEY": cls.GOOGLE_MAPS_API_KEY,
            "SUPABASE_URL": cls.SUPABASE_URL,
            "SUPABASE_KEY": cls.SUPABASE_KEY,
        }
        print("\n--- 🔑 API Key Load Check ---")
        for name, value in keys.items():
            status = "✅ Loaded" if value else "❌ MISSING"
            if "KEY" in name or "SECRET" in name or "TOKEN" in name:
                 display_value = f"{value[:4]}..." if value else "None"
            else:
                 display_value = value if value else "None"
            print(f"{name}: {status} ({display_value})")
        print("------------------------------\n")

# 起動時に一度だけチェックを実行
Config.debug_print_keys()