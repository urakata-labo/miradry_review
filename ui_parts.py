import streamlit as st
from datetime import datetime, timedelta

def render_create_tab(actions, region):
    """【投稿作成】タブのUI描画"""
    c1, c2 = st.columns([1, 1])
    
    with c1:
        st.subheader("1. 口コミ原文")
        st.text_area("収集データ等", height=350, key="input_area")
        st.button("AIでスレッド構成を作成", type="primary", on_click=actions.generate_contents)

    with c2:
        st.subheader("2. スレッド構成プレビュー")
        
        st.caption("【親ポスト：要約】")
        st.text_area("140字以内", height=120, key="output_area")
        
        if st.session_state.output_detail:
            st.caption("【リプライ1：詳細レポート】")
            st.text_area("詳細レポート", height=150, key="output_detail")
        else:
            st.caption("【リプライ1：なし】")
            st.info("口コミが短いため詳細レポートは生成されません。")
        
        # 固定リプライのプレビュー
        st.caption("【リプライ2：固定案内】")
        # 編集中のIDがあればそれを、なければ新規発行と表示
        mgmt_label = f"#M{st.session_state.editing_post_id:03d}" if st.session_state.editing_post_id else "#M(新規発行)"
        
        fixed_preview = (
            "※出典：Googleレビューより要約\n"
            "※効果や経過には個人差があります\n\n"
            "詳細クリニック名はLINEで個別回答中\n"
            "https://lin.ee/VQKyxFJ\n"
            f"管理番号：{mgmt_label}"
        )
        st.text_area("固定リプライ内容", value=fixed_preview, height=130, disabled=True)
        
        st.divider()
        st.button("今すぐスレッド投稿を実行", on_click=actions.post_now, args=(region,), use_container_width=True)
        
        ca, cb = st.columns(2)
        with ca:
            st.date_input("予約日", value=datetime.now(), key="sch_date")
            st.button("💾 下書き保存", on_click=actions.save_as_draft, args=(region,), use_container_width=True)
        with cb:
            st.time_input("予約時刻", value=datetime.now() + timedelta(hours=1), key="sch_time")
            st.button("📅 予約", on_click=actions.schedule_post, args=(region,), use_container_width=True)

def render_log_tab(db, actions):
    """【運用ログ】タブのUI描画"""
    st.subheader("🗄️ 運用ログ（管理番号付き）")
    df = db.load_all_posts_with_clinic()
    if df.empty: return st.info("履歴がありません。")

    disp_df = df[['mgmt_code', 'status', 'scheduled_at', 'source_clinic', 'generated_text']]
    disp_df.columns = ['管理番号', '状態', '予定時間', '元ネタ', '投稿要約']
    st.dataframe(disp_df, use_container_width=True, hide_index=True)

    sel_id = st.selectbox("詳細操作するIDを選択", df['id'].tolist())
    if sel_id:
        row = df[df['id'] == sel_id].iloc[0]
        st.info(f"🆔 管理番号: {row['mgmt_code']} | 🏥 元ネタ: {row['source_clinic']}")
        st.text_area("要約本文", row['generated_text'], height=100, disabled=True)
        if row['generated_detail']:
            st.text_area("詳細レポート", row['generated_detail'], height=150, disabled=True)
        
        ca, cb = st.columns(2)
        ca.button("📝 編集へ戻す", on_click=actions.sync_to_editor, 
                  args=(row['generated_text'], row['generated_detail'], row['original_text'], row['source_raw_id'], row['id']), key="log_sync")
        if cb.button("🗑️ 削除", key="log_del"):
            db.delete_post(sel_id)
            st.rerun()

def render_collect_tab(db, coll, actions):
    """【口コミ収集】タブのUI描画"""
    st.subheader("🔍 Google Maps 口コミ収集")
    
    with st.expander("収集設定", expanded=False):
        st.caption("※「ミラドライ」「わきが」などの重要ワードが含まれる口コミのみを抽出して保存します。")
        kws = st.text_input("検索キーワード（クリニック名や地域名）", value="ミラドライ 東京, ミラドライ 評判")
        if st.button("収集実行"):
            with st.spinner("Google Mapsから収集中..."):
                new = coll.collect_all([k.strip() for k in kws.split(",")])
                count = db.save_raw_data(new)
            st.success(f"{count}件を新規保存しました。")

    st.divider()
    
    st.subheader("未処理の口コミ一覧")
    raw_df = db.get_unprocessed_raw_data()
    
    if raw_df.empty: 
        return st.info("現在、未処理の口コミはありません。")
    
    st.caption(f"残り {len(raw_df)} 件")

    # カード形式でループ表示
    for i, row in raw_df.iterrows():
        # st.container(border=True) はStreamlitのバージョンによっては未対応だが
        # requirements.txtでバージョン指定していないため、安全策でmarkdownの枠線かdividerを使う
        # ここでは視認性を高めるため、markdownでカード風デザインにする
        
        with st.container():
            st.markdown(f"#### 🏥 {row['clinic_name']}")
            st.caption(f"Source: {row['source']} | Date: {row['collected_at']}")
            
            # 本文の表示（長い場合は折りたたむか、スクロールなど）
            st.info(row['content'])
            
            if row['clinic_url']:
                st.markdown(f"🔗 [Google Mapsで見る]({row['clinic_url']})")
            
            c1, c2 = st.columns([1, 1])
            with c1:
                # 作成タブへ情報を送って遷移
                st.button(
                    "✍️ 記事にする", 
                    key=f"use_{row['id']}", 
                    type="primary",
                    on_click=actions.sync_to_editor, 
                    args=("", "", row['content'], row['id']),
                    use_container_width=True
                )
            with c2:
                # 却下ボタン（DBで処理済みにする）
                if st.button("🗑️ 却下する", key=f"del_{row['id']}", use_container_width=True):
                    db.mark_raw_data_as_processed(row['id'])
                    st.rerun()
            
            st.divider()