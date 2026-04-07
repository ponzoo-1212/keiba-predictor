"""
主要種牡馬の血統適性データベース。
スコアは 0.0〜1.0 のベースライン（最適条件で最大に近づく）。
"""

# 距離カテゴリ（m）
SPRINT   = (1000, 1400)
MILE     = (1400, 1800)
MIDDLE   = (1800, 2200)
LONG     = (2200, 9999)

# 各種牡馬の特性
# surface_scores: {'芝': float, 'ダート': float}  (0〜1)
# distance_peak: (min_m, max_m)  最も成績が出やすい距離帯
# traits: 馬の傾向（説明文リスト）
SIRE_DB: dict[str, dict] = {
    # ────────────── ディープインパクト系 ──────────────
    'ディープインパクト': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.5},
        'distance_peak': (1800, 2400),
        'traits': ['末脚鋭利', '長距離スタミナ', '芝での瞬発力'],
    },
    'キズナ': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.55},
        'distance_peak': (1800, 2400),
        'traits': ['ディープ系スタミナ', '長めの距離で本領発揮'],
    },
    'リアルスティール': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (1600, 2000),
        'traits': ['マイル〜中距離向き', '瞬発力型'],
    },
    'サトノダイヤモンド': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.5},
        'distance_peak': (2000, 2800),
        'traits': ['スタミナ型', '長距離適性高い'],
    },
    'ロジャーバローズ': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.50},
        'distance_peak': (1600, 2400),
        'traits': ['中距離向き', 'ディープ系持続力'],
    },
    # ────────────── ハーツクライ系 ──────────────
    'ハーツクライ': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (2000, 3200),
        'traits': ['長距離スペシャリスト', '末脚持続', '大箱コース向き'],
    },
    'ジャスタウェイ': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (1600, 2000),
        'traits': ['切れ味抜群', 'マイル〜中距離'],
    },
    'スワーヴリチャード': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.60},
        'distance_peak': (1800, 2400),
        'traits': ['中距離向き', '安定した末脚'],
    },
    # ────────────── キングカメハメハ系 ──────────────
    'キングカメハメハ': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.80},
        'distance_peak': (1400, 2000),
        'traits': ['芝ダート兼用', '中距離主体', '早熟傾向'],
    },
    'ルーラーシップ': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.65},
        'distance_peak': (2000, 2800),
        'traits': ['ステイヤー気質', '外回りコース適性'],
    },
    'ドゥラメンテ': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.60},
        'distance_peak': (1800, 2400),
        'traits': ['パワーと瞬発力', '大舞台に強い'],
    },
    'レイデオロ': {
        'surface_scores': {'芝': 0.92, 'ダート': 0.55},
        'distance_peak': (1800, 2400),
        'traits': ['中距離型', '安定した差し脚'],
    },
    # ────────────── ロードカナロア系 ──────────────
    'ロードカナロア': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.75},
        'distance_peak': (1000, 1600),
        'traits': ['スプリント〜マイル最強', '高い瞬発力', '早熟'],
    },
    'アーモンドアイ': {  # 牝馬だが種牡馬代わりに参考
        'surface_scores': {'芝': 1.0, 'ダート': 0.4},
        'distance_peak': (1600, 2000),
        'traits': ['芝マイル〜中距離', 'スピード型'],
    },
    # ────────────── エピファネイア系 ──────────────
    'エピファネイア': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (2000, 2500),
        'traits': ['パワー型中長距離', '大型馬多い', '成長型'],
    },
    'エフフォーリア': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (1800, 2200),
        'traits': ['高い総合力', '中距離万能'],
    },
    # ────────────── モーリス系 ──────────────
    'モーリス': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.55},
        'distance_peak': (1600, 2000),
        'traits': ['マイル〜中距離精鋭', '高いスピード持続'],
    },
    # ────────────── オルフェーヴル系 ──────────────
    'オルフェーヴル': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.65},
        'distance_peak': (2000, 3200),
        'traits': ['スタミナ型', '気性難も潜在能力高い', '長距離向き'],
    },
    'エポカドーロ': {
        'surface_scores': {'芝': 0.80, 'ダート': 0.85},
        'distance_peak': (1800, 2400),
        'traits': ['ダート中距離向き', '粘り強い先行力'],
    },
    # ────────────── ゴールドシップ系 ──────────────
    'ゴールドシップ': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.60},
        'distance_peak': (2200, 3600),
        'traits': ['超長距離スペシャリスト', '力強いステイヤー'],
    },
    # ────────────── ダイワメジャー系 ──────────────
    'ダイワメジャー': {
        'surface_scores': {'芝': 0.85, 'ダート': 0.70},
        'distance_peak': (1400, 1800),
        'traits': ['マイラー系', '先行力強い', '洋芝もこなす'],
    },
    'スズカコーズウェイ': {
        'surface_scores': {'芝': 0.80, 'ダート': 0.80},
        'distance_peak': (1200, 1600),
        'traits': ['スプリント向き', '芝ダート兼用'],
    },
    # ────────────── 外国産種牡馬 ──────────────
    'Frankel': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.50},
        'distance_peak': (1600, 2000),
        'traits': ['欧州型芝マイラー', '高いスピード基礎値'],
    },
    'Galileo': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.45},
        'distance_peak': (2000, 2800),
        'traits': ['欧州型ステイヤー系', '芝長距離向き'],
    },
    'Dubawi': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.75},
        'distance_peak': (1400, 2000),
        'traits': ['万能型', 'マイル〜中距離', '芝ダートこなす'],
    },
    'Medaglia d\'Oro': {
        'surface_scores': {'芝': 0.60, 'ダート': 1.0},
        'distance_peak': (1600, 2000),
        'traits': ['米国型ダート中距離', 'パワー系'],
    },
    'Curlin': {
        'surface_scores': {'芝': 0.55, 'ダート': 1.0},
        'distance_peak': (1800, 2200),
        'traits': ['ダートステイヤー', '底力型'],
    },
    'Uncle Mo': {
        'surface_scores': {'芝': 0.65, 'ダート': 0.95},
        'distance_peak': (1200, 1800),
        'traits': ['ダートスプリント〜マイル', '速い上がり'],
    },
    'War Front': {
        'surface_scores': {'芝': 0.85, 'ダート': 0.80},
        'distance_peak': (1200, 1600),
        'traits': ['スプリント系', '芝ダート兼用', '早熟'],
    },
    'Scat Daddy': {
        'surface_scores': {'芝': 0.85, 'ダート': 0.85},
        'distance_peak': (1200, 1800),
        'traits': ['スプリント〜マイル万能', '早熟系'],
    },
    'American Pharoah': {
        'surface_scores': {'芝': 0.75, 'ダート': 0.95},
        'distance_peak': (1600, 2200),
        'traits': ['ダート中距離向き', 'スピードとスタミナ両立'],
    },
    'Justify': {
        'surface_scores': {'芝': 0.65, 'ダート': 0.95},
        'distance_peak': (1800, 2400),
        'traits': ['ダート中長距離', 'パワー型'],
    },
    # ────────────── その他国内種牡馬 ──────────────
    'シルバーステート': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (1600, 2000),
        'traits': ['芝マイル〜中距離', '高い素質馬多い'],
    },
    'コントレイル': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.50},
        'distance_peak': (1800, 2400),
        'traits': ['芝中距離スペシャリスト', '瞬発力と持続力'],
    },
    'グランアレグリア': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.45},
        'distance_peak': (1200, 1600),
        'traits': ['芝スプリント〜マイル', '圧倒的スピード'],
    },
    'タイトルホルダー': {
        'surface_scores': {'芝': 0.92, 'ダート': 0.55},
        'distance_peak': (2400, 3600),
        'traits': ['長距離逃げ先行型', 'スタミナ豊富'],
    },
    'クロノジェネシス': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.70},
        'distance_peak': (2000, 2500),
        'traits': ['芝中距離', '多様なコース適性'],
    },
    'スターズオンアース': {
        'surface_scores': {'芝': 0.95, 'ダート': 0.55},
        'distance_peak': (1600, 2400),
        'traits': ['芝マイル〜中長距離', '高い完成度'],
    },
    'ソーヴァリアント': {
        'surface_scores': {'芝': 0.90, 'ダート': 0.60},
        'distance_peak': (1800, 2200),
        'traits': ['中距離型', '安定した差し脚'],
    },
    'ブリックスアンドモルタル': {
        'surface_scores': {'芝': 1.0, 'ダート': 0.50},
        'distance_peak': (1600, 2000),
        'traits': ['芝マイル〜中距離', '高いスピード'],
    },
    'カレンブラックヒル': {
        'surface_scores': {'芝': 0.85, 'ダート': 0.65},
        'distance_peak': (1200, 1600),
        'traits': ['マイラー系', '先行力強い'],
    },
    'ヴィクトワールピサ': {
        'surface_scores': {'芝': 0.85, 'ダート': 0.80},
        'distance_peak': (1600, 2000),
        'traits': ['芝ダート兼用', '中距離向き'],
    },
    'カナロア': {  # エイシンフラッシュ等と混同回避用エイリアス
        'surface_scores': {'芝': 0.95, 'ダート': 0.75},
        'distance_peak': (1000, 1600),
        'traits': ['スプリント〜マイル特化'],
    },
}

# デフォルト（未知の種牡馬）
DEFAULT_PROFILE = {
    'surface_scores': {'芝': 0.70, 'ダート': 0.70},
    'distance_peak': (1200, 2400),
    'traits': ['データ不足（平均値を使用）'],
}


def get_profile(sire_name: str) -> dict:
    """種牡馬名から適性プロフィールを返す（部分一致対応）"""
    if sire_name in SIRE_DB:
        return SIRE_DB[sire_name]
    # 部分一致
    for k, v in SIRE_DB.items():
        if k in sire_name or sire_name in k:
            return v
    return DEFAULT_PROFILE


def score(sire_name: str, distance: int, surface: str) -> float:
    """
    血統適性スコアを 0〜100 で返す。
    - surface_score: 馬場適性
    - distance_score: 距離適性（ピーク距離帯との差で減点）
    """
    profile = get_profile(sire_name)

    # 馬場適性
    surf_score = profile['surface_scores'].get(surface, 0.65)

    # 距離適性
    lo, hi = profile['distance_peak']
    if lo <= distance <= hi:
        dist_score = 1.0
    else:
        gap = min(abs(distance - lo), abs(distance - hi))
        dist_score = max(0.0, 1.0 - gap / 1000)

    return round((surf_score * 0.5 + dist_score * 0.5) * 100, 1)


def describe(sire_name: str) -> str:
    profile = get_profile(sire_name)
    return '・'.join(profile['traits'])
