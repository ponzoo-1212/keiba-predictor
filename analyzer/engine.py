"""
競馬予想エンジン。
各馬のスコアを算出し、上位馬を選出する。
"""

from analyzer import bloodline as bl
from config import SCORE_WEIGHTS


class RaceAnalyzer:
    def analyze(self, race_data: dict) -> dict:
        info = race_data['info']
        horses = race_data['horses']
        distance = info.get('distance', 0)
        surface = info.get('surface', '芝')
        venue = info.get('venue', '')

        scored_horses = []
        for horse in horses:
            scores = self._score_horse(horse, distance, surface, venue)
            horse['scores'] = scores
            horse['total_score'] = self._weighted_total(scores)
            horse['reasons'] = self._build_reasons(horse, scores, distance, surface)
            scored_horses.append(horse)

        # スコア降順ソート
        scored_horses.sort(key=lambda h: h['total_score'], reverse=True)
        for rank, h in enumerate(scored_horses, 1):
            h['pred_rank'] = rank

        return {'info': info, 'horses': scored_horses}

    # ------------------------------------------------------------------ #
    #  個別スコア算出
    # ------------------------------------------------------------------ #

    def _score_horse(self, horse: dict, distance: int, surface: str, venue: str) -> dict:
        history = horse.get('history', [])
        return {
            'form':      self._form_score(history),
            'distance':  self._distance_score(history, distance),
            'surface':   self._surface_score(history, surface),
            'jockey':    self._jockey_score(horse),
            'bloodline': self._bloodline_score(horse, distance, surface),
            'venue':     self._venue_score(history, venue),
        }

    def _weighted_total(self, scores: dict) -> float:
        total = sum(scores[k] * SCORE_WEIGHTS[k] for k in SCORE_WEIGHTS)
        return round(total, 2)

    # ---- 近走成績 ----
    def _form_score(self, history: list[dict]) -> float:
        if not history:
            return 50.0  # データなし → 中間値
        pts, weights = 0.0, 0.0
        for i, rec in enumerate(history[:5]):
            finish = rec.get('finish')
            num = rec.get('num_horses', 10) or 10
            if finish is None:
                continue
            # 着順を割合に変換（1着=100、最下位=0）
            place_pct = max(0, (num - finish) / max(num - 1, 1)) * 100
            w = 5 - i  # 直近ほど重み大
            pts += place_pct * w
            weights += w * 100
        return round(pts / weights * 100, 1) if weights else 50.0

    # ---- 距離適性 ----
    def _distance_score(self, history: list[dict], target: int) -> float:
        if not target:
            return 50.0
        wins, places, runs = 0, 0, 0
        for rec in history[:10]:
            d = rec.get('distance', 0)
            if not d:
                continue
            if abs(d - target) <= 400:  # ±400m を「同距離帯」とみなす
                runs += 1
                f = rec.get('finish')
                if f == 1:
                    wins += 1
                if f and f <= 3:
                    places += 1
        if runs == 0:
            return 55.0  # 実績なし → 少し低め
        win_rate = wins / runs
        place_rate = places / runs
        return round((win_rate * 0.6 + place_rate * 0.4) * 100, 1)

    # ---- 馬場適性（芝/ダート） ----
    def _surface_score(self, history: list[dict], target: str) -> float:
        wins, places, runs = 0, 0, 0
        for rec in history[:15]:
            if rec.get('surface') != target:
                continue
            runs += 1
            f = rec.get('finish')
            if f == 1:
                wins += 1
            if f and f <= 3:
                places += 1
        if runs == 0:
            return 55.0
        return round((wins / runs * 0.6 + places / runs * 0.4) * 100, 1)

    # ---- 騎手スコア ----
    def _jockey_score(self, horse: dict) -> float:
        """
        シンプルに騎手名から経験スコアを付与。
        本来は騎手の当該コース成績を使うべきだが、
        API 制約のためランキング騎手には高スコアを付与。
        """
        top_jockeys = {
            '川田将雅': 90, 'ルメール': 92, 'デムーロ': 85,
            '福永祐一': 85, '武豊': 88, '松山弘平': 82,
            '横山武史': 83, '横山典弘': 80, '戸崎圭太': 84,
            '池添謙一': 80, '藤岡佑介': 78, '岩田康誠': 79,
            '和田竜二': 77, '浜中俊': 78, '丸山元気': 76,
            'バシュロ': 82, 'モレイラ': 90, 'レーン': 88,
            '北村友一': 77, '幸英明': 76, '松若風馬': 75,
            '岩田望来': 78, '西村淳也': 77, '坂井瑠星': 82,
            '三浦皇成': 77, '津村明秀': 75, '菅原明良': 76,
            '荻野極': 74, '原優介': 73, '石橋脩': 76,
            'Aシュタルケ': 82, 'Cデムーロ': 84,
        }
        jockey = horse.get('jockey', '')
        for name, sc in top_jockeys.items():
            if name in jockey:
                return float(sc)
        # 知らない騎手は中間値
        return 65.0

    # ---- 血統スコア ----
    def _bloodline_score(self, horse: dict, distance: int, surface: str) -> float:
        sire = horse.get('sire', '')
        if not sire:
            # 馬名から種牡馬を類推（ここでは簡易的にデフォルト）
            return 60.0
        return bl.score(sire, distance, surface)

    # ---- 当該コース実績 ----
    def _venue_score(self, history: list[dict], venue: str) -> float:
        if not venue:
            return 55.0
        wins, places, runs = 0, 0, 0
        for rec in history[:20]:
            if venue not in rec.get('venue', ''):
                continue
            runs += 1
            f = rec.get('finish')
            if f == 1:
                wins += 1
            if f and f <= 3:
                places += 1
        if runs == 0:
            return 55.0
        return round((wins / runs * 0.6 + places / runs * 0.4) * 100, 1)

    # ------------------------------------------------------------------ #
    #  予想根拠の生成
    # ------------------------------------------------------------------ #

    def _build_reasons(self, horse: dict, scores: dict, distance: int, surface: str) -> list[str]:
        reasons = []
        form_s = scores['form']
        dist_s = scores['distance']
        surf_s = scores['surface']
        jock_s = scores['jockey']
        bl_s   = scores['bloodline']
        ven_s  = scores['venue']

        if form_s >= 70:
            reasons.append(f'近走好調（近走スコア {form_s:.0f}）')
        elif form_s <= 35:
            reasons.append(f'近走不振（近走スコア {form_s:.0f}）')

        if dist_s >= 65:
            reasons.append(f'この距離帯で実績あり（距離スコア {dist_s:.0f}）')
        elif dist_s <= 35:
            reasons.append(f'この距離帯での実績が薄い')

        if surf_s >= 65:
            reasons.append(f'{"芝" if surface == "芝" else "ダート"}適性高い（{surf_s:.0f}）')
        elif surf_s <= 35:
            reasons.append(f'{"芝" if surface == "芝" else "ダート"}での成績は低調')

        if jock_s >= 85:
            reasons.append(f'トップ騎手 {horse.get("jockey", "")} が騎乗')
        elif jock_s >= 78:
            reasons.append(f'実力騎手 {horse.get("jockey", "")} が騎乗')

        sire = horse.get('sire', '')
        if sire:
            desc = bl.describe(sire)
            reasons.append(f'血統（{sire}）: {desc}')

        if ven_s >= 65:
            reasons.append(f'当コース実績良好（{ven_s:.0f}）')

        return reasons or ['特筆事項なし']
