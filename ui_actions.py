import streamlit as st
from datetime import datetime

class UIActions:
    def __init__(self, db, ai, x):
        self.db = db
        self.ai = ai
        self.x = x

    def _log(self, msg):
        from datetime import datetime
        if "event_logs" not in st.session_state: st.session_state.event_logs = []
        ts = datetime.now().strftime("%H:%M:%S")
        st.session_state.event_logs.insert(0, f"[{ts}] {msg}")

    def generate_contents(self):
        """AI生成。ミラドライ以外の口コミは警告を出して中断する"""
        self._log("🔘 AI生成ボタン押下")
        input_text = st.session_state.input_area
        if not input_text: return
        
        with st.spinner("Grok-3が内容を精査中..."):
            # まずはShortモードで判定と生成を行う
            result = self.ai.generate_post(input_text, "Short")
            
            # AIが「ミラドライではない」と判断した場合
            if "[REJECT]" in result:
                st.error("⚠️ この口コミはミラドライに関する内容ではないと判断されました。生成を中断します。")
                return

            # 正常な場合
            st.session_state.output_area = result
            
            # ソースが長い場合は詳細も生成
            if len(input_text) >= 200:
                st.session_state.output_detail = self.ai.generate_post(input_text, "Long")
            else:
                st.session_state.output_detail = ""
            self._log("✅ AI生成完了")

    def sync_to_editor(self, text, detail="", original="", raw_id=None, post_id=None):
        self._log(f"📥 データ同期中 (Tab:0へ)")
        st.session_state.output_area = text
        st.session_state.output_detail = detail
        st.session_state.input_area = original
        st.session_state.source_raw_id = raw_id
        st.session_state.editing_post_id = post_id
        st.session_state.active_tab_index = 0
        st.session_state.manual_tab_lock = True  # ロックをかける

    def save_as_draft(self, region):
        post_id = self.db.save_post(
            st.session_state.input_area, st.session_state.output_area, 
            detail=st.session_state.output_detail,
            region=region, status='draft', source_raw_id=st.session_state.source_raw_id
        )
        st.session_state.editing_post_id = post_id
        st.success(f"💾 下書き保存完了 (#M{post_id:03d})")

    def schedule_post(self, region):
        dt = datetime.combine(st.session_state.sch_date, st.session_state.sch_time)
        post_id = self.db.save_post(
            st.session_state.input_area, st.session_state.output_area,
            detail=st.session_state.output_detail,
            region=region, status='scheduled', 
            scheduled_at=dt.strftime('%Y-%m-%d %H:%M:%S'),
            source_raw_id=st.session_state.source_raw_id
        )
        st.session_state.editing_post_id = post_id
        st.success(f"📅 予約完了 (#M{post_id:03d})")

    def post_now(self, region):
        if not st.session_state.output_area:
            return st.error("内容がありません。")

        # ID確定
        if st.session_state.editing_post_id:
            post_id = st.session_state.editing_post_id
        else:
            post_id = self.db.save_post(
                st.session_state.input_area, st.session_state.output_area,
                detail=st.session_state.output_detail,
                region=region, status='processing',
                source_raw_id=st.session_state.source_raw_id
            )
        
        mgmt_code = f"#M{post_id:03d}"
        
        # スレッド構築
        thread_parts = [st.session_state.output_area]
        if st.session_state.output_detail:
            thread_parts.append(st.session_state.output_detail)
        
        fixed_reply = (
            "※出典：Googleレビューより要約\n"
            "※効果や経過には個人差があります\n\n"
            "詳細クリニック名はLINEで個別回答中\n"
            "https://lin.ee/VQKyxFJ\n"
            f"管理番号：{mgmt_code}"
        )
        thread_parts.append(fixed_reply)

        with st.spinner(f"Xへ投稿中 ({mgmt_code})..."):
            current_reply_id = None
            first_tweet_id = None
            
            for i, part in enumerate(thread_parts):
                ok, msg, tid = self.x.post_tweet(part, reply_to_id=current_reply_id)
                if not ok: break
                if i == 0: first_tweet_id = tid
                current_reply_id = tid
            
            if first_tweet_id:
                self.db.update_to_posted(post_id, first_tweet_id)
                st.session_state.editing_post_id = post_id
                st.success(f"✅ 投稿完了 {mgmt_code}")