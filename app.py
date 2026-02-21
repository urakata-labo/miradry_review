import streamlit as st
from config import Config
from database import DatabaseManager
from ai_service import AIService
from x_service import XService
from collector_service import CollectorService
from ui_actions import UIActions
from ui_parts import render_create_tab, render_log_tab, render_collect_tab

def check_password():
    """Returns `True` if the user had a correct password."""

    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if st.session_state["password"] == Config.APP_PASSWORD:
            st.session_state["password_correct"] = True
            # パスワード入力欄を消すためにrerun (Streamlitの仕様)
            # st.experimental_rerun() は deprecated なので単に True verで進めるか、
            # あるいは最新の st.rerun() を使う。
            del st.session_state["password"]  # パスワードをセッションから削除
        else:
            st.session_state["password_correct"] = False

    # パスワードが未設定なら認証なしで通す（開発用など）
    if not Config.APP_PASSWORD:
        return True

    if "password_correct" not in st.session_state:
        # First run, show input for password.
        st.text_input(
            "Password", type="password", on_change=password_entered, key="password"
        )
        return False
    elif not st.session_state["password_correct"]:
        # Password not correct, show input + error.
        st.text_input(
            "Password", type="password", on_change=password_entered, key="password"
        )
        st.error("😕 Password incorrect")
        return False
    else:
        # Password correct.
        return True

def init_session_state():
    """初期状態の定義"""
    if "active_tab_index" not in st.session_state:
        st.session_state.active_tab_index = 0 # 初期タブは作成画面
    
    defaults = {
        "input_area": "", 
        "output_area": "", 
        "output_detail": "",
        "source_raw_id": None, 
        "editing_post_id": None, 
        "reply_target_id": "",
        "sch_date": None,
        "sch_time": None
    }
    for key, val in defaults.items():
        if key not in st.session_state: st.session_state[key] = val

def main():
    st.set_page_config(page_title=Config.PAGE_TITLE, layout="wide")

    # --- 認証チェック ---
    if not check_password():
        st.stop()
    
    init_session_state()

    db, ai, x, coll = DatabaseManager(), AIService(), XService(), CollectorService()
    actions = UIActions(db, ai, x)

    # --- 動作ログの記録用 ---
    if "event_logs" not in st.session_state:
        st.session_state.event_logs = []

    def log_event(msg):
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        st.session_state.event_logs.insert(0, f"[{ts}] {msg}")
        if len(st.session_state.event_logs) > 8:
            st.session_state.event_logs.pop()

    # 実行開始ログ
    if st.session_state.get("last_active_index") != st.session_state.active_tab_index:
        log_event(f"🔄 遷移検知: {st.session_state.active_tab_index}")
        st.session_state.last_active_index = st.session_state.active_tab_index

    # --- サイドバー ---
    st.sidebar.title("🤖 稼働状況")
    all_p = db.load_all_posts_with_clinic()
    st.sidebar.metric("予約待ち", len(all_p[all_p['status'] == 'scheduled']))
    st.sidebar.metric("未処理ネタ", len(db.get_unprocessed_raw_data()))
    
    region = st.sidebar.selectbox("配信エリア", Config.REGIONS)

    st.sidebar.divider()
    show_debug = st.sidebar.checkbox("🪲 デバッグログを表示", key="show_debug")
    if show_debug:
        st.sidebar.subheader("実行履歴(最新順)")
        for log in st.session_state.event_logs:
            st.sidebar.caption(log)
        st.sidebar.write("---")
        st.sidebar.json({
            "active_tab": st.session_state.active_tab_index,
            "id": st.session_state.editing_post_id
        })

    # --- タブの切り替え (streamlit-option-menu) ---
    from streamlit_option_menu import option_menu
    
    # 描画直前のインデックスを記憶
    pre_render_idx = st.session_state.active_tab_index

    selected_tab = option_menu(
        menu_title=None,
        options=["投稿作成", "運用ログ", "口コミ収集"],
        icons=["pencil-square", "clock-history", "search"],
        default_index=pre_render_idx,
        orientation="horizontal",
        # keyを特定することで、プログラムからの変更時のみコンポーネントをリセット
        key=f"tab_menu_{pre_render_idx}",
        styles={
            "container": {"padding": "0!important", "background-color": "#f8f9fa"},
            "icon": {"color": "#ff4b4b", "font-size": "16px"}, 
            "nav-link": {"font-size": "14px", "text-align": "center", "margin":"0px", "--hover-color": "#eee"},
            "nav-link-selected": {"background-color": "#ff4b4b", "color": "white"},
        }
    )

    # メニューの戻り値を判定
    tab_map = {"投稿作成": 0, "運用ログ": 1, "口コミ収集": 2}
    menu_idx = tab_map.get(selected_tab, 0)

    # 強固な同期ガード：
    # ボタン押下等で既に active_tab_index が書き換わっている場合、
    # メニュー部品が返す「古い値」は1回だけ無視して、プログラム側の指示を優先する
    if st.session_state.active_tab_index != menu_idx:
        # もし「描画直前」と「メニューの戻り値」が違う場合
        # ユーザーが実際にメニューをクリックしたのか、あるいは単なるRerunによる不整合かを判定する
        # ここでは「Keyの動的変更」により、プログラム遷移時はメニューが強制リセットされるため、
        # 基本的に menu_idx は正しい値を返してくるはずだが、安全のためにログに残す。
        if pre_render_idx == menu_idx:
            # 変化なし
            pass
        else:
            log_event(f"🖱️ メニュー操作: {selected_tab}")
            st.session_state.active_tab_index = menu_idx

    st.divider()

    # 表示するタブの切り替え
    if st.session_state.active_tab_index == 0:
        render_create_tab(actions, region)
    elif st.session_state.active_tab_index == 1:
        render_log_tab(db, actions)
    elif st.session_state.active_tab_index == 2:
        render_collect_tab(db, coll, actions)

if __name__ == "__main__":
    main()