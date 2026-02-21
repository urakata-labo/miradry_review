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

    # --- サイドバー ---
    st.sidebar.title("🤖 稼働状況")
    all_p = db.load_all_posts_with_clinic()
    st.sidebar.metric("予約待ち", len(all_p[all_p['status'] == 'scheduled']))
    st.sidebar.metric("未処理ネタ", len(db.get_unprocessed_raw_data()))
    st.sidebar.divider()
    
    region = st.sidebar.selectbox("配信エリア", Config.REGIONS)

    # --- タブの切り替え (streamlit-option-menu) ---
    from streamlit_option_menu import option_menu
    
    # アイコン: https://icons.getbootstrap.com/
    
    # プログラムからの遷移（ボタン押下等）を反映させるため、manual_select の代わりとして
    # key を動的に変更する方法などが考えられるが、
    # シンプルに default_index を session_state と同期させる
    
    selected_tab = option_menu(
        menu_title=None,
        options=["投稿作成", "運用ログ", "口コミ収集"],
        icons=["pencil-square", "clock-history", "search"],
        default_index=st.session_state.active_tab_index,
        orientation="horizontal",
        key=f"menu_{st.session_state.active_tab_index}",  # keyを変えることで強制再描画
        styles={
            "container": {"padding": "0!important", "background-color": "#f8f9fa"},
            "icon": {"color": "#ff4b4b", "font-size": "16px"}, 
            "nav-link": {"font-size": "14px", "text-align": "center", "margin":"0px", "--hover-color": "#eee"},
            "nav-link-selected": {"background-color": "#ff4b4b", "color": "white"},
        }
    )

    # メニューの選択結果をインデックスに変換して同期
    if selected_tab == "投稿作成":
        st.session_state.active_tab_index = 0
    elif selected_tab == "運用ログ":
        st.session_state.active_tab_index = 1
    elif selected_tab == "口コミ収集":
        st.session_state.active_tab_index = 2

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