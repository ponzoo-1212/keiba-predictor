#!/usr/bin/env python3
"""
競馬予想システム - メインエントリーポイント

使い方:
    python main.py "天皇賞"            # レース名で検索（本日前後）
    python main.py "天皇賞" --date 2025-04-27
    python main.py 202506050811        # レースIDを直接指定
    python main.py "天皇賞" --top 5   # 上位5頭表示
    python main.py --demo              # デモモード（ネット不要）
"""

import argparse
import sys
import io

# Windows で UTF-8 出力を強制
if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from rich.console import Console

console = Console(file=sys.stdout, highlight=False)


def main():
    parser = argparse.ArgumentParser(
        description='競馬予想システム',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument('race', nargs='?', help='レース名またはレースID（12桁）')
    parser.add_argument('--date', '-d', help='開催日 YYYY-MM-DD', default=None)
    parser.add_argument('--top', '-t', type=int, default=3, help='上位何頭表示するか（デフォルト3）')
    parser.add_argument('--verbose', '-v', action='store_true', help='詳細表示')
    parser.add_argument('--demo', action='store_true', help='デモモード（ネット接続不要）')
    args = parser.parse_args()

    if args.demo or not args.race:
        _run_demo(args.top)
        return

    from scraper.netkeiba import NetkeibaScrapers
    from analyzer.engine import RaceAnalyzer
    from display.terminal import RaceDisplay

    scraper = NetkeibaScrapers()
    analyzer = RaceAnalyzer()
    display = RaceDisplay()

    # ---- レースID 取得 ----
    query = args.race.strip()
    if query.isdigit() and len(query) == 12:
        race_id = query
        console.print(f'[cyan]レースID:[/cyan] {race_id}')
    else:
        console.print(f'[cyan]検索中:[/cyan] "{query}" ...')
        try:
            races = scraper.search_race(query, args.date)
        except Exception as e:
            console.print(f'[red]検索エラー:[/red] {e}')
            sys.exit(1)

        if not races:
            console.print(f'[red]"{query}" に一致するレースが見つかりませんでした。[/red]')
            console.print('[dim]ヒント: --date YYYY-MM-DD で日付を指定するか、レースID(12桁)を直接入力してください。[/dim]')
            sys.exit(1)

        if len(races) == 1:
            race_id = races[0]['id']
            console.print(f'[green]レース確定:[/green] {races[0]["name"]} ({races[0]["date"]} {races[0]["venue"]})')
        else:
            console.print(f'[yellow]{len(races)} 件のレースが見つかりました。最初のものを使用します。[/yellow]')
            for i, r in enumerate(races[:5]):
                marker = '→' if i == 0 else '  '
                console.print(f'  {marker} {r["name"]} ({r["date"]} {r["venue"]}) id={r["id"]}')
            race_id = races[0]['id']

    # ---- データ取得 ----
    console.print(f'[cyan]出馬表を取得中...[/cyan]')
    try:
        race_data = scraper.get_race_data(race_id)
    except Exception as e:
        console.print(f'[red]データ取得エラー:[/red] {e}')
        sys.exit(1)

    if not race_data['horses']:
        console.print('[yellow]出走馬が取得できませんでした。出馬表がまだ発表されていない可能性があります。[/yellow]')
        sys.exit(1)

    console.print(f'[green]{len(race_data["horses"])} 頭の出走馬を取得しました。分析中...[/green]')

    # ---- 分析 & 表示 ----
    results = analyzer.analyze(race_data)
    display.show(results, top_n=args.top, verbose=args.verbose)


# ------------------------------------------------------------------ #
#  デモモード
# ------------------------------------------------------------------ #

def _run_demo(top_n: int):
    """サンプルデータで予想の動作を確認するデモ"""
    from analyzer.engine import RaceAnalyzer
    from display.terminal import RaceDisplay

    console.print('[bold yellow]デモモード[/bold yellow]: サンプルレースで予想を表示します。\n')

    sample_race = {
        'id': '202505050811',
        'info': {
            'name': '天皇賞（春）',
            'venue': '京都',
            'surface': '芝',
            'distance': 3200,
            'track_condition': '良',
        },
        'horses': [
            {
                'umaban': '1', 'waku': '1',
                'name': 'タイトルホルダー', 'sex_age': '牡7',
                'jockey': '横山和生', 'jockey_id': '',
                'trainer': '栗田博憲', 'body_weight': '476', 'odds': '4.2',
                'sire': 'タイトルホルダー',
                'history': [
                    {'date': '2025-03-30', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 1, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2024-11-24', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 2, 'num_horses': 13, 'track_condition': '稍重'},
                    {'date': '2024-06-23', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 1, 'num_horses': 10, 'track_condition': '良'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 1, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-12-24', 'venue': '阪神', 'surface': '芝', 'distance': 2500, 'finish': 3, 'num_horses': 14, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '2', 'waku': '1',
                'name': 'ドゥレッツァ', 'sex_age': '牡5',
                'jockey': 'ルメール', 'jockey_id': '',
                'trainer': '尾関知人', 'body_weight': '482', 'odds': '3.1',
                'sire': 'ドゥラメンテ',
                'history': [
                    {'date': '2025-02-23', 'venue': '阪神', 'surface': '芝', 'distance': 2200, 'finish': 1, 'num_horses': 14, 'track_condition': '良'},
                    {'date': '2024-10-20', 'venue': '東京', 'surface': '芝', 'distance': 2400, 'finish': 2, 'num_horses': 16, 'track_condition': '良'},
                    {'date': '2024-06-23', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 3, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-10-22', 'venue': '京都', 'surface': '芝', 'distance': 2400, 'finish': 1, 'num_horses': 18, 'track_condition': '良'},
                    {'date': '2023-09-17', 'venue': '中山', 'surface': '芝', 'distance': 2200, 'finish': 1, 'num_horses': 16, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '3', 'waku': '2',
                'name': 'ブローザホーン', 'sex_age': '牡6',
                'jockey': '菅原明良', 'jockey_id': '',
                'trainer': '吉岡辰弥', 'body_weight': '468', 'odds': '5.8',
                'sire': 'エピファネイア',
                'history': [
                    {'date': '2025-03-30', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 2, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2024-06-23', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 1, 'num_horses': 10, 'track_condition': '重'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 2, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-12-24', 'venue': '阪神', 'surface': '芝', 'distance': 2500, 'finish': 5, 'num_horses': 14, 'track_condition': '良'},
                    {'date': '2023-11-05', 'venue': '東京', 'surface': '芝', 'distance': 2400, 'finish': 4, 'num_horses': 18, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '4', 'waku': '2',
                'name': 'プリュムドール', 'sex_age': '牡5',
                'jockey': '川田将雅', 'jockey_id': '',
                'trainer': '斉藤崇史', 'body_weight': '458', 'odds': '6.5',
                'sire': 'ハーツクライ',
                'history': [
                    {'date': '2025-02-23', 'venue': '阪神', 'surface': '芝', 'distance': 2200, 'finish': 3, 'num_horses': 14, 'track_condition': '良'},
                    {'date': '2024-12-22', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 4, 'num_horses': 16, 'track_condition': '良'},
                    {'date': '2024-10-20', 'venue': '京都', 'surface': '芝', 'distance': 2400, 'finish': 2, 'num_horses': 15, 'track_condition': '良'},
                    {'date': '2024-06-23', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 6, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-09-17', 'venue': '中山', 'surface': '芝', 'distance': 2000, 'finish': 1, 'num_horses': 18, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '5', 'waku': '3',
                'name': 'シルヴァーソニック', 'sex_age': '牡8',
                'jockey': '池添謙一', 'jockey_id': '',
                'trainer': 'オブライエン', 'body_weight': '502', 'odds': '18.0',
                'sire': 'オルフェーヴル',
                'history': [
                    {'date': '2025-01-26', 'venue': '中京', 'surface': '芝', 'distance': 3000, 'finish': 4, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 5, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-04-30', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 3, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2022-04-24', 'venue': '阪神', 'surface': '芝', 'distance': 3200, 'finish': 2, 'num_horses': 14, 'track_condition': '稍重'},
                    {'date': '2021-04-25', 'venue': '阪神', 'surface': '芝', 'distance': 3200, 'finish': 1, 'num_horses': 11, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '6', 'waku': '3',
                'name': 'メイショウブレゲ', 'sex_age': '牡6',
                'jockey': '浜中俊', 'jockey_id': '',
                'trainer': '矢作芳人', 'body_weight': '474', 'odds': '22.0',
                'sire': 'ゴールドシップ',
                'history': [
                    {'date': '2025-03-02', 'venue': '阪神', 'surface': '芝', 'distance': 3200, 'finish': 3, 'num_horses': 13, 'track_condition': '稍重'},
                    {'date': '2024-10-14', 'venue': '京都', 'surface': '芝', 'distance': 3000, 'finish': 7, 'num_horses': 15, 'track_condition': '良'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 4, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-12-24', 'venue': '阪神', 'surface': '芝', 'distance': 2500, 'finish': 8, 'num_horses': 14, 'track_condition': '良'},
                    {'date': '2023-03-19', 'venue': '阪神', 'surface': '芝', 'distance': 2600, 'finish': 2, 'num_horses': 16, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '7', 'waku': '4',
                'name': 'アフリカンゴールド', 'sex_age': '牡9',
                'jockey': '和田竜二', 'jockey_id': '',
                'trainer': '西村真幸', 'body_weight': '492', 'odds': '45.0',
                'sire': 'ルーラーシップ',
                'history': [
                    {'date': '2025-01-26', 'venue': '中京', 'surface': '芝', 'distance': 3000, 'finish': 6, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 8, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-04-30', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 6, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2022-04-24', 'venue': '阪神', 'surface': '芝', 'distance': 3200, 'finish': 7, 'num_horses': 14, 'track_condition': '稍重'},
                    {'date': '2021-04-25', 'venue': '阪神', 'surface': '芝', 'distance': 3200, 'finish': 9, 'num_horses': 11, 'track_condition': '良'},
                ],
            },
            {
                'umaban': '8', 'waku': '4',
                'name': 'ハーパー', 'sex_age': '牝5',
                'jockey': '岩田望来', 'jockey_id': '',
                'trainer': '友道康夫', 'body_weight': '438', 'odds': '12.0',
                'sire': 'ハーツクライ',
                'history': [
                    {'date': '2025-03-30', 'venue': '阪神', 'surface': '芝', 'distance': 3000, 'finish': 3, 'num_horses': 12, 'track_condition': '良'},
                    {'date': '2024-11-24', 'venue': '阪神', 'surface': '芝', 'distance': 2000, 'finish': 2, 'num_horses': 16, 'track_condition': '良'},
                    {'date': '2024-04-28', 'venue': '京都', 'surface': '芝', 'distance': 3200, 'finish': 4, 'num_horses': 11, 'track_condition': '良'},
                    {'date': '2023-10-22', 'venue': '京都', 'surface': '芝', 'distance': 2200, 'finish': 1, 'num_horses': 18, 'track_condition': '良'},
                    {'date': '2023-06-25', 'venue': '阪神', 'surface': '芝', 'distance': 2200, 'finish': 2, 'num_horses': 16, 'track_condition': '良'},
                ],
            },
        ],
    }

    analyzer = RaceAnalyzer()
    display = RaceDisplay()
    results = analyzer.analyze(sample_race)
    display.show(results, top_n=top_n)


if __name__ == '__main__':
    main()
