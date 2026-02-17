from openai import OpenAI
from config import Config

class AIService:
    """Grok APIとの通信を管理するクラス"""
    def __init__(self):
        if not Config.XAI_API_KEY:
            self.client = None
        else:
            self.client = OpenAI(
                api_key=Config.XAI_API_KEY, 
                base_url=Config.XAI_BASE_URL
            )

    def generate_post(self, input_text, mode):
        """スレッド構成に最適化されたコンテンツ生成（SEOキーワード対応版）"""
        if not self.client:
            return "Error: XAI_API_KEY not found."

        # 判定と生成を同時に行うシステムプロンプト
        system_prompt = f"""
        あなたはミラドライ専門のSNS運用担当です。
        
        【重要ミッション】
        1. 入力された口コミが「ミラドライ（わきが・多汗症治療）」に関するものか厳密に判定。
        2. ミラドライ以外の施術（脱毛等）であれば、冒頭に「[REJECT]」とだけ出力。
        
        【投稿文作成ルール】
        1. **「要約」という言葉は一切使用禁止**です。
        2. 冒頭に必ず以下のいずれかの【見出し】をつけて開始してください。
           - 【ミラドライ口コミ】
           - 【ミラドライレビュー】
           - 【ミラドライ経過レポート】
           - 【ミラドライ体験談】
           ※口コミの内容に合わせて最も適切なものを選択してください。
        3. ハッシュタグは使用禁止（シャドウバン対策）。
        4. 中立的かつ客観的な語り口を維持すること。
        """

        if mode == "Short":
            mode_instruction = """
            【構成案】
            1行目：指定の見出し
            2行目以降：140字以内で、効果・痛み・経過がわかるように箇条書き（・）で簡潔に。
            """
        else:
            mode_instruction = """
            【構成案】
            1行目：指定の見出し（例：【ミラドライ詳細レポート】等にアレンジ可）
            2行目以降：300字程度で、施術中の感覚や術後の具体的なエピソードを記述。
            """

        try:
            response = self.client.chat.completions.create(
                model=Config.XAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt + mode_instruction},
                    {"role": "user", "content": f"【判定対象の口コミ】\n{input_text}"},
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"AI Generation Error: {e}"