import sys, io, os, re, json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from flask import Flask, render_template, request, jsonify, Response

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import requests as req_lib
from bs4 import BeautifulSoup

app = Flask(__name__)

VENUES = {
    '盛岡': '35', '水沢': '36',
    '浦和': '42', '船橋': '43', '大井': '44', '川崎': '45',
    '金沢': '46', '笠松': '47', '名古屋': '48',
    '園田': '50', '姫路': '51',
    '高知': '53', '佐賀': '54',
}

sess = req_lib.Session()
sess.headers.update({'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'ja', 'Referer': 'https://nar.netkeiba.com/'})

def fs(url):
    r = sess.get(url, timeout=12); r.encoding = 'EUC-JP'
    return BeautifulSoup(r.text, 'lxml')

def build_race_id(venue_name, race_num, kaisai_date):
    code = VENUES.get(venue_name, '')
    if not code: return None
    d = kaisai_date.replace('-', '')
    try:
        soup = fs(f'https://nar.netkeiba.com/top/race_list_sub.html?kaisai_date={d}')
        rn = f'{int(race_num):02d}'
        for a in soup.select('a[href*="race_id="]'):
            rid = re.search(r'race_id=(\d{12})', a['href'])
            if rid:
                r = rid.group(1)
                if r[4:6] == code and r[10:12] == rn:
                    return r
    except:
        pass
    return None

def get_hist(horse_id):
    try:
        r = sess.get(f'https://db.netkeiba.com/horse/result/{horse_id}/', timeout=12)
        r.encoding = 'EUC-JP'
        s = BeautifulSoup(r.text, 'lxml')
        tbl = s.select_one('table.db_h_race_results')
        if not tbl: return []
        ths = [th.get_text(strip=True) for th in tbl.find_all('th')]
        hist = []
        for row in tbl.select('tbody tr')[:10]:
            cs = [td.get_text(strip=True) for td in row.find_all('td')]
            if not cs: continue
            rec = dict(zip(ths, cs))
            dm = re.search(r'([芝ダ障])(\d{3,4})', rec.get('距離', ''))
            surface = ('芝' if dm.group(1) == '芝' else 'ダート') if dm else 'ダート'
            distance = int(dm.group(2)) if dm else 0
            fr = rec.get('着順', '')
            finish = int(re.sub(r'[^\d]', '', fr)) if re.sub(r'[^\d]', '', fr) else None
            nr = rec.get('頭数', '')
            num = int(re.sub(r'[^\d]', '', nr)) if re.sub(r'[^\d]', '', nr) else 0
            hist.append({'date': rec.get('日付', ''), 'venue': rec.get('開催', ''),
                'race': rec.get('レース名', ''), 'surface': surface, 'distance': distance,
                'condition': rec.get('馬場', ''), 'finish': finish, 'num_horses': num})
        return hist
    except:
        return []

def score_horse(hist, target_distance, target_surface, target_venue):
    if hist:
        pts, weights = 0.0, 0.0
        for i, r in enumerate(hist[:5]):
            f = r.get('finish'); n = r.get('num_horses', 10) or 10
            if f is None: continue
            pct = max(0, (n - f) / max(n - 1, 1)) * 100
            w = 5 - i
            pts += pct * w; weights += w * 100
        form = round(pts / weights * 100, 1) if weights else 50.0
    else:
        form = 50.0

    wins = places = runs = 0
    for r in hist[:10]:
        if abs(r.get('distance', 0) - target_distance) <= 300:
            runs += 1
            if r.get('finish') == 1: wins += 1
            if r.get('finish') and r['finish'] <= 3: places += 1
    dist = round((wins/runs*0.6 + places/runs*0.4)*100, 1) if runs else 55.0

    wins = places = runs = 0
    for r in hist[:15]:
        if r.get('surface') == target_surface:
            runs += 1
            if r.get('finish') == 1: wins += 1
            if r.get('finish') and r['finish'] <= 3: places += 1
    surface_s = round((wins/runs*0.6 + places/runs*0.4)*100, 1) if runs else 55.0

    wins = places = runs = 0
    for r in hist[:20]:
        if target_venue in r.get('venue', ''):
            runs += 1
            if r.get('finish') == 1: wins += 1
            if r.get('finish') and r['finish'] <= 3: places += 1
    venue_s = round((wins/runs*0.6 + places/runs*0.4)*100, 1) if runs else 50.0

    total = form*0.40 + dist*0.20 + surface_s*0.15 + venue_s*0.25
    return {'form': form, 'distance': dist, 'surface': surface_s, 'venue': venue_s, 'total': round(total, 1)}

def build_reasons(horse, scores, target_surface):
    reasons = []
    if scores['form'] >= 75: reasons.append(f'近走好調（スコア{scores["form"]:.0f}）')
    elif scores['form'] <= 35: reasons.append(f'近走不振（スコア{scores["form"]:.0f}）')
    if scores['distance'] >= 60: reasons.append('この距離帯で好走実績あり')
    if scores['surface'] >= 65: reasons.append(f'{target_surface}適性高い')
    elif scores['surface'] <= 30: reasons.append(f'{target_surface}での実績乏しい')
    if scores['venue'] >= 65: reasons.append('当コース実績良好')
    return reasons or ['データに基づく標準評価']

@app.route('/')
def index():
    today = date.today().strftime('%Y-%m-%d')
    return render_template('index.html', venues=sorted(VENUES.keys()), today=today)

@app.route('/predict', methods=['POST'])
def predict():
    data = request.json
    venue_name = data.get('venue', '')
    race_num = data.get('race_num', '1')
    kaisai_date = data.get('date', date.today().strftime('%Y-%m-%d'))

    race_id = build_race_id(venue_name, race_num, kaisai_date)
    if not race_id:
        return jsonify({'error': f'{venue_name} {race_num}Rのレース情報が見つかりませんでした。出馬表発表前の可能性があります。'}), 404

    try:
        with ThreadPoolExecutor(max_workers=2) as ex:
            f1 = ex.submit(fs, f'https://nar.netkeiba.com/race/shutuba.html?race_id={race_id}')
            f2 = ex.submit(fs, f'https://nar.netkeiba.com/odds/index.html?race_id={race_id}')
            soup = f1.result(); osoup = f2.result()
    except Exception as e:
        return jsonify({'error': f'データ取得失敗: {e}'}), 500

    rn = soup.select_one('.RaceName')
    rd = soup.select_one('.RaceData01')
    race_name = rn.get_text(strip=True) if rn else f'{venue_name}{race_num}R'
    conditions_raw = rd.get_text(strip=True) if rd else ''
    dm = re.search(r'([芝ダ障])(\d{3,4})m', conditions_raw)
    surface = '芝' if (dm and dm.group(1) == '芝') else 'ダート'
    distance = int(dm.group(2)) if dm else 0
    cond_m = re.search(r'(良|稍重|重|不良)', conditions_raw)
    track_cond = cond_m.group(1) if cond_m else '不明'
    time_m = re.search(r'(\d+:\d+)発走', conditions_raw)
    start_time = time_m.group(1) if time_m else ''

    odds = {}
    ot = osoup.select_one('table.RaceOdds_HorseList_Table.Ninki')
    if ot:
        for row in ot.select('tr'):
            cs = [td.get_text(strip=True) for td in row.find_all('td')]
            if len(cs) >= 6:
                odds[cs[2]] = {'pop': cs[0], 'odds': cs[5], 'fuku': cs[6] if len(cs) > 6 else ''}

    tbl = soup.select_one('table.RaceTable01.ShutubaTable')
    if not tbl:
        return jsonify({'error': '出馬表テーブルが見つかりません'}), 500

    horses_raw = []
    for row in tbl.select('tr.HorseList'):
        cs = [td.get_text(strip=True) for td in row.find_all('td')]
        ha = row.select_one('a[href*="horse"]')
        ja = row.select_one('a[href*="jockey"]')
        ta = row.select_one('a[href*="trainer"]')
        if not ha: continue
        m = re.search(r'/horse/(\w+)', ha['href'])
        hid = m.group(1) if m else ''
        horses_raw.append({'waku': cs[0], 'umaban': cs[1],
            'name': ha.get_text(strip=True),
            'sex_age': cs[4] if len(cs) > 4 else '',
            'kin': cs[5] if len(cs) > 5 else '',
            'jockey': ja.get_text(strip=True) if ja else '',
            'trainer': ta.get_text(strip=True) if ta else '',
            'horse_id': hid})

    if not horses_raw:
        return jsonify({'error': '出走馬が取得できませんでした'}), 500

    def fetch_horse(h):
        return h, get_hist(h['horse_id'])

    with ThreadPoolExecutor(max_workers=min(len(horses_raw), 10)) as ex:
        results = list(ex.map(fetch_horse, horses_raw))

    horses_scored = []
    for h, hist in results:
        od = odds.get(h['umaban'], {})
        scores = score_horse(hist, distance, surface, venue_name)
        h['history'] = hist[:5]
        h['scores'] = scores
        h['odds'] = od.get('odds', '-')
        h['fuku'] = od.get('fuku', '-')
        h['pop'] = od.get('pop', '-')
        h['reasons'] = build_reasons(h, scores, surface)
        horses_scored.append(h)

    horses_scored.sort(key=lambda x: x['scores']['total'], reverse=True)
    for i, h in enumerate(horses_scored):
        h['pred_rank'] = i + 1

    top3 = [h['umaban'] for h in horses_scored[:3]]
    sanrentan = [f"{top3[0]}→{top3[1]}→{top3[2]}", f"{top3[0]}→{top3[2]}→{top3[1]}"]
    if len(horses_scored) > 3:
        t4 = horses_scored[3]['umaban']
        sanrentan += [f"{top3[0]}→{top3[1]}→{t4}", f"{top3[0]}→{top3[2]}→{t4}"]

    return jsonify({
        'race': {'id': race_id, 'name': race_name, 'venue': venue_name,
            'surface': surface, 'distance': distance,
            'track_condition': track_cond, 'start_time': start_time,
            'num_horses': len(horses_scored)},
        'horses': horses_scored,
        'sanrentan': sanrentan,
        'top3': horses_scored[:3],
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
