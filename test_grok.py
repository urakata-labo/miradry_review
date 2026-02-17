import os
import sys
from dotenv import load_dotenv
from openai import OpenAI

# .envファイルから環境変数を読み込む
load_dotenv()

# APIキーの取得確認
XAI_API_KEY = os.getenv("XAI_API_KEY")

if not XAI_API_KEY:
    print("❌ Error: .envファイルに XAI_API_KEY が設定されていません。")
    print("手順: .env.example を .env にリネームし、キーを貼り付けてください。")
    sys.exit(1)

# xAIクライアントの初期化 (OpenAI互換)
client = OpenAI(
    api_key=XAI_API_KEY,
    base_url="https://api.x.ai/v1",
)

# テスト用データ（仕様書の入力例と同じステマ風テキスト）
sample_input = """
〇〇クリニックの院長先生は神！他院では断られたけどここは大丈夫でした。
麻酔も全然痛くなくて、術後の腫れもなくて感動！絶対にここにするべき！
"""

# システムプロンプト（仕様書 v1.1準拠）
system_prompt = """
あなたは「ミラドライ治療の公平な記録係」です。
ユーザーから提供された口コミテキスト（Input）をもとに、X（Twitter）への投稿文を作成してください。

【制約事項】
1. **中立性の維持:** 特定のクリニック名、医師名、場所はすべて削除・抽象化してください。（例：「〇〇クリニック」→「あるクリニック」）
2. **ステマの排除:** 「最高」「神」「絶対おすすめ」などの過剰な感情表現や宣伝文句は削除し、事実のみを残してください。
3. **トーン&マナー:** - 問いかけ（「〜ですか？」「〜しましょう」）は禁止。
   - 独り言、備忘録のような淡々とした口調（「〜とのこと」「〜というケースも」）。
   - 読者の不安を煽りすぎない、冷静な視点。
4. **構造:** - 1行目：【トピックの要約（キャッチーに）】
   - 本文：2〜3行で要点をまとめる。
   - 末尾：免責「※個人差あり」＋ ハッシュタグ。
"""

print(f"\n--- 📝 Input Text (元データ) ---\n{sample_input}")
print("\n--- 🤖 Connecting to Grok API... ---")

try:
    # APIリクエスト
    # UPDATE: grok-beta is deprecated, using grok-3
    response = client.chat.completions.create(
        model="grok-3", 
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"【入力データ】\n{sample_input}"},
        ],
        temperature=0.7, # 創造性の調整（0.0〜1.0）
    )
    
    generated_text = response.choices[0].message.content
    
    print("\n--- ✅ Generated Output (生成結果) ---\n")
    print(generated_text)
    print("\n-------------------------------------")

except Exception as e:
    print(f"\n❌ Error calling Grok API: {e}")