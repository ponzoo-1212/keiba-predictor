"""
netkeiba.com スクレイパー
- レース検索
- 出馬表取得
- 馬の過去成績取得
- 騎手成績取得
"""

import re
import time
import requests
from bs4 import BeautifulSoup
from config import HEADERS, VENUE_CODES
from scraper import cache as cache_mod


class NetkeibaScrapers:
    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    # ------------------------------------------------------------------ #
    #  内部ユーティリティ
    # ------------------------------------------------------------------ #

    def _fetch(self, url: str) -> BeautifulSoup:
        cached = cache_mod.get(url)
        if cached:
            return BeautifulSoup(cached, 'lxml')
        time.sleep(self.delay)
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding
            html = resp.text
        except Exception as e:
            raise RuntimeError(f"取得失敗: {url}\n{e}")
        cache_mod.set(url, html)
        return BeautifulSoup(html, 'lxml')

    @staticmethod
    def _text(tag) -> str:
        return tag.get_text(strip=True) if tag else ''

    # ------------------------------------------------------------------ #
    #  レース検索
    # ------------------------------------------------------------------ #

    def search_race(self, query: str, date: str | None = None) -> list[dict]:
        """
        レース名 or 日付でレースを検索する。
        date は 'YYYY-MM-DD' 形式。未指定なら今日～3日後を走査。
        """
        from datetime import date as dt_date, timedelta
        import datetime

        if date:
            dates = [date.replace('-', '')]
        else:
            today = dt_date.today()
            dates = [(today + timedelta(days=i)).strftime('%Y%m%d') for i in range(4)]

        results = []
        for d in dates:
            races = self._get_race_list(d)
            for r in races:
                if query in r['name'] or query == r['id']:
                    results.append(r)

        # 重複除去
        seen = set()
        unique = []
        for r in results:
            if r['id'] not in seen:
                seen.add(r['id'])
                unique.append(r)
        return unique

    def _get_race_list(self, yyyymmdd: str) -> list[dict]:
        url = f"https://race.netkeiba.com/top/race_list.html?kaisai_date={yyyymmdd}"
        try:
            soup = self._fetch(url)
        except RuntimeError:
            return []

        races = []
        for a in soup.select('a[href*="race_id="]'):
            href = a['href']
            m = re.search(r'race_id=(\d{12})', href)
            if not m:
                continue
            race_id = m.group(1)
            name = self._text(a)
            venue_code = race_id[4:6]
            venue = VENUE_CODES.get(venue_code, venue_code)
            races.append({'id': race_id, 'name': name, 'date': yyyymmdd, 'venue': venue})
        return races

    # ------------------------------------------------------------------ #
    #  出馬表取得
    # ------------------------------------------------------------------ #

    def get_race_data(self, race_id: str) -> dict:
        url = f"https://race.netkeiba.com/race/shutuba.html?race_id={race_id}"
        soup = self._fetch(url)
        info = self._parse_race_info(soup, race_id)
        horses = self._parse_shutuba(soup, race_id, info)
        return {'id': race_id, 'info': info, 'horses': horses}

    def _parse_race_info(self, soup: BeautifulSoup, race_id: str) -> dict:
        info: dict = {}

        # レース名
        for sel in ['.RaceName', '.race_name', 'h1.RaceName', '.RaceData01 h1']:
            tag = soup.select_one(sel)
            if tag:
                info['name'] = self._text(tag)
                break
        info.setdefault('name', f'レース {race_id}')

        # 開催場・距離・馬場
        for sel in ['.RaceData01', '.race_data01', '.RaceInfo']:
            tag = soup.select_one(sel)
            if tag:
                raw = self._text(tag)
                info['raw_conditions'] = raw
                # 距離
                m = re.search(r'([芝ダ障])(\d{3,4})m', raw)
                if m:
                    info['surface'] = '芝' if m.group(1) == '芝' else 'ダート'
                    info['distance'] = int(m.group(2))
                # 馬場状態
                m2 = re.search(r'(良|稍重|重|不良)', raw)
                if m2:
                    info['track_condition'] = m2.group(1)
                break

        venue_code = race_id[4:6]
        info['venue'] = VENUE_CODES.get(venue_code, venue_code)
        info['year'] = race_id[:4]
        info.setdefault('surface', '芝')
        info.setdefault('distance', 0)
        info.setdefault('track_condition', '不明')
        return info

    def _parse_shutuba(self, soup: BeautifulSoup, race_id: str, info: dict) -> list[dict]:
        horses = []
        # いくつかのテーブルセレクターを試みる
        table = (
            soup.select_one('table.Shutuba_Table') or
            soup.select_one('table#shutuba_table') or
            soup.select_one('.HorseList')
        )
        if not table:
            return horses

        for row in table.select('tr.HorseList, tr[class*="HorseList"]'):
            horse = self._parse_horse_row(row, race_id, info)
            if horse:
                horses.append(horse)

        return horses

    def _parse_horse_row(self, row, race_id: str, info: dict) -> dict | None:
        cells = row.find_all('td')
        if len(cells) < 5:
            return None

        horse: dict = {}

        # 馬番・枠番
        waku = row.select_one('.Waku, [class*="Waku"]')
        umaban = row.select_one('.Umaban, [class*="Umaban"]')
        horse['waku'] = self._text(waku) or ''
        horse['umaban'] = self._text(umaban) or ''
        if not horse['umaban']:
            # フォールバック: 最初の数値セルから
            for c in cells[:3]:
                t = self._text(c)
                if t.isdigit():
                    horse['umaban'] = t
                    break

        # 馬名・馬ID
        horse_a = row.select_one('td.Horse a, td[class*="Horse"] a')
        if horse_a:
            horse['name'] = self._text(horse_a)
            href = horse_a.get('href', '')
            m = re.search(r'/horse/(\w+)/?', href)
            horse['horse_id'] = m.group(1) if m else ''
        else:
            return None  # 馬名がなければスキップ

        # 性齢
        for sel in ['.Barei', '[class*="Barei"]', '.Age']:
            tag = row.select_one(sel)
            if tag:
                horse['sex_age'] = self._text(tag)
                break
        horse.setdefault('sex_age', '')

        # 斤量
        for sel in ['.Jockey + td', '.Burden', '[class*="Burden"]']:
            tag = row.select_one(sel)
            if tag:
                horse['weight_carry'] = self._text(tag)
                break
        horse.setdefault('weight_carry', '')

        # 騎手・騎手ID
        jockey_a = row.select_one('td.Jockey a, [class*="Jockey"] a')
        if jockey_a:
            horse['jockey'] = self._text(jockey_a)
            href = jockey_a.get('href', '')
            m = re.search(r'/jockey/(\w+)/?', href)
            horse['jockey_id'] = m.group(1) if m else ''
        else:
            horse['jockey'] = ''
            horse['jockey_id'] = ''

        # 調教師
        trainer_tag = row.select_one('.Trainer a, [class*="Trainer"] a')
        horse['trainer'] = self._text(trainer_tag) if trainer_tag else ''

        # 馬体重
        weight_tag = row.select_one('.Weight, [class*="Weight"]')
        horse['body_weight'] = self._text(weight_tag) if weight_tag else ''

        # オッズ
        odds_tag = row.select_one('.Odds, [class*="Odds"], .Popular')
        horse['odds'] = self._text(odds_tag) if odds_tag else ''

        # 過去成績を取得
        if horse.get('horse_id'):
            horse['history'] = self.get_horse_history(horse['horse_id'])
        else:
            horse['history'] = []

        return horse

    # ------------------------------------------------------------------ #
    #  馬の過去成績
    # ------------------------------------------------------------------ #

    def get_horse_history(self, horse_id: str) -> list[dict]:
        url = f"https://db.netkeiba.com/horse/{horse_id}/"
        try:
            soup = self._fetch(url)
        except RuntimeError:
            return []

        records = []
        table = soup.select_one('table.db_h_race_results, table.race_table_01')
        if not table:
            return records

        headers = [self._text(th) for th in table.select('thead th')]
        for row in table.select('tbody tr'):
            cols = [self._text(td) for td in row.select('td')]
            if not cols:
                continue
            rec = dict(zip(headers, cols))
            # 正規化
            parsed = self._normalize_history_row(rec, row)
            records.append(parsed)

        return records[:20]  # 直近20戦

    def _normalize_history_row(self, rec: dict, row) -> dict:
        """netkeiba の各列名が変わりうるので、複数パターンで解釈する"""
        def g(*keys):
            for k in keys:
                if k in rec and rec[k]:
                    return rec[k]
            return ''

        # 着順
        finish_raw = g('着順', '着', 'Rank')
        finish = None
        if finish_raw.isdigit():
            finish = int(finish_raw)

        # 距離・馬場
        dist_raw = g('距離', 'コース', 'Dist')
        surface, distance = '', 0
        m = re.search(r'([芝ダ障])(\d{3,4})', dist_raw)
        if m:
            surface = '芝' if m.group(1) == '芝' else 'ダート'
            distance = int(m.group(2))

        # 開催場
        venue_raw = g('開催', '場所', 'Track', '競馬場')

        # 頭数
        num_raw = g('頭数', '出走頭数', 'Field')
        num_horses = int(num_raw) if num_raw.isdigit() else 0

        # タイム
        time_raw = g('タイム', 'Time', '走破時計')

        return {
            'date': g('日付', '年月日', 'Date'),
            'venue': venue_raw,
            'race_name': g('レース名', 'Race', 'レース'),
            'surface': surface,
            'distance': distance,
            'track_condition': g('馬場', '状態', 'Cond'),
            'finish': finish,
            'num_horses': num_horses,
            'time': time_raw,
            'margin': g('着差', 'Margin'),
            'jockey': g('騎手', 'Jockey'),
            'weight_carry': g('斤量', 'Weight'),
        }

    # ------------------------------------------------------------------ #
    #  騎手成績
    # ------------------------------------------------------------------ #

    def get_jockey_stats(self, jockey_id: str) -> dict:
        if not jockey_id:
            return {}
        url = f"https://db.netkeiba.com/jockey/result/recent/{jockey_id}/"
        try:
            soup = self._fetch(url)
        except RuntimeError:
            return {}

        stats: dict = {'wins': 0, 'runs': 0, 'win_rate': 0.0}
        table = soup.select_one('table.race_table_01')
        if not table:
            return stats

        total_wins, total_runs = 0, 0
        for row in table.select('tbody tr'):
            cols = row.select('td')
            if len(cols) < 5:
                continue
            texts = [self._text(c) for c in cols]
            try:
                wins = int(texts[1]) if texts[1].isdigit() else 0
                runs_m = re.search(r'(\d+)', texts[-2] if len(texts) > 4 else '')
                runs = int(runs_m.group(1)) if runs_m else 0
                total_wins += wins
                total_runs += runs
            except Exception:
                pass

        stats['wins'] = total_wins
        stats['runs'] = total_runs
        stats['win_rate'] = total_wins / total_runs if total_runs else 0.0
        return stats
