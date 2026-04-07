HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
    'Referer': 'https://race.netkeiba.com/',
}

CACHE_DIR = '.cache'

VENUE_CODES = {
    '01': '札幌', '02': '函館', '03': '福島', '04': '新潟',
    '05': '東京', '06': '中山', '07': '中京', '08': '京都',
    '09': '阪神', '10': '小倉',
}

# スコア重み付け
SCORE_WEIGHTS = {
    'form':      0.30,   # 近走成績
    'distance':  0.20,   # 距離適性
    'surface':   0.15,   # 馬場適性（芝/ダート）
    'jockey':    0.15,   # 騎手成績
    'bloodline': 0.10,   # 血統適性
    'venue':     0.10,   # 当該コース実績
}
