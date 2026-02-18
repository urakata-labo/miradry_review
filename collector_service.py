import requests
from config import Config

class CollectorService:
    def __init__(self):
        self.api_key = Config.GOOGLE_MAPS_API_KEY
        self.enabled = bool(self.api_key)

    def collect_all(self, keywords):
        if not self.enabled: return []
        all_data = []
        for kw in keywords:
            place_ids = self._search_places(kw)
            for pid in place_ids:
                all_data.extend(self._get_place_reviews(pid))
        return all_data

    def _search_places(self, query):
        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        try:
            res = requests.get(url, params={"query": query, "key": self.api_key, "language": "ja"})
            return [p["place_id"] for p in res.json().get("results", [])]
        except Exception as e:
            print(f"Search Error: {e}")
            return []

    def _get_place_reviews(self, place_id):
        url = "https://maps.googleapis.com/maps/api/place/details/json"
        # fieldsに url を追加してマップ上のリンクを取得する
        try:
            res = requests.get(url, params={
                "place_id": place_id, 
                "fields": "name,reviews,url", 
                "key": self.api_key, 
                "language": "ja"
            })
            result = res.json().get("result", {})
            clinic_name = result.get("name", "Unknown Clinic")
            clinic_url = result.get("url", "")
            reviews = result.get("reviews", [])
            
            # ミラドライに関連するキーワード（フィルタリング用）
            RELEVANT_KEYWORDS = ["ミラドライ", "miradry", "わきが", "ワキガ", "多汗症", "汗", "におい", "臭い", "わき"]
            
            results = []
            for r in reviews:
                content = r.get('text', '')
                if not content:
                    continue
                
                # キーワードが含まれているかチェック
                if any(kw in content for kw in RELEVANT_KEYWORDS):
                    results.append({
                        "id": f"{place_id}_{r.get('time')}", 
                        "source": "google_maps", 
                        "clinic_name": clinic_name,
                        "clinic_url": clinic_url,
                        "content": content
                    })
                else:
                    # デバッグ用（必要に応じてコメントアウト）
                    # print(f"Skipped unrelated review for {clinic_name}")
                    pass
            
            return results
        except Exception as e:
            print(f"Details Error: {e}")
            return []