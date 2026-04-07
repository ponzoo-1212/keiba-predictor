"""
Rich を使ったターミナル出力。
"""

import sys
import io

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich import box
from rich.text import Text
from rich.rule import Rule

# Windows で UTF-8 出力を強制
if sys.platform == 'win32':
    _utf8_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    console = Console(file=_utf8_stdout, highlight=False)
else:
    console = Console(highlight=False)

MEDALS = ['[1]', '[2]', '[3]', '[4]', '[5]']
RANK_COLORS = ['bold gold1', 'bold grey70', 'bold dark_orange', 'white', 'white']


class RaceDisplay:
    def show(self, results: dict, top_n: int = 3, verbose: bool = False) -> None:
        info = results['info']
        horses = results['horses']

        self._show_race_header(info)
        self._show_entry_table(horses, verbose)
        self._show_top_picks(horses, top_n)

    # ------------------------------------------------------------------ #
    #  レースヘッダー
    # ------------------------------------------------------------------ #

    def _show_race_header(self, info: dict) -> None:
        console.print()
        console.print(Rule(style='bright_blue'))
        title = Text(info.get('name', 'レース'), style='bold bright_white')
        details = (
            f"[cyan]{info.get('venue', '')}[/cyan]  "
            f"[yellow]{info.get('surface', '')} "
            f"{info.get('distance', '')}m[/yellow]  "
            f"馬場: [green]{info.get('track_condition', '―')}[/green]"
        )
        console.print(Panel(
            f"[bold]{title}[/bold]\n{details}",
            border_style='bright_blue',
            expand=False,
            padding=(0, 2),
        ))

    # ------------------------------------------------------------------ #
    #  出走全頭テーブル
    # ------------------------------------------------------------------ #

    def _show_entry_table(self, horses: list[dict], verbose: bool) -> None:
        table = Table(
            title='[bold]出走馬一覧[/bold]',
            box=box.ROUNDED,
            header_style='bold cyan',
            border_style='bright_blue',
            show_lines=True,
        )
        table.add_column('枠', justify='center', width=3)
        table.add_column('馬番', justify='center', width=4)
        table.add_column('馬名', min_width=14)
        table.add_column('性齢', justify='center', width=5)
        table.add_column('騎手', min_width=10)
        table.add_column('調教師', min_width=8)
        table.add_column('オッズ', justify='right', width=6)
        table.add_column('予想\nスコア', justify='center', width=7)
        table.add_column('予想順位', justify='center', width=6)

        for h in sorted(horses, key=lambda x: int(x.get('umaban') or 99)):
            rank = h.get('pred_rank', 99)
            score = h.get('total_score', 0)
            rank_color = RANK_COLORS[rank - 1] if rank <= 5 else 'white'
            medal = MEDALS[rank - 1] if rank <= 5 else str(rank)

            name_text = h.get('name', '?')
            if rank == 1:
                name_text = f'[bold gold1]{name_text}[/bold gold1]'
            elif rank <= 3:
                name_text = f'[bold]{name_text}[/bold]'

            table.add_row(
                h.get('waku', ''),
                h.get('umaban', ''),
                name_text,
                h.get('sex_age', ''),
                h.get('jockey', ''),
                h.get('trainer', ''),
                h.get('odds', ''),
                f'[{rank_color}]{score:.1f}[/{rank_color}]',
                f'[{rank_color}]{medal}[/{rank_color}]',
            )

        console.print()
        console.print(table)

    # ------------------------------------------------------------------ #
    #  イチオシ馬
    # ------------------------------------------------------------------ #

    def _show_top_picks(self, horses: list[dict], top_n: int) -> None:
        console.print()
        console.print(Rule('[bold yellow] イチオシ馬 [/bold yellow]', style='yellow'))
        console.print()

        panels = []
        for h in horses[:top_n]:
            rank = h['pred_rank']
            medal = MEDALS[rank - 1] if rank <= 5 else f'#{rank}'
            score = h.get('total_score', 0)
            name = h.get('name', '?')
            jockey = h.get('jockey', '?')
            umaban = h.get('umaban', '?')
            waku = h.get('waku', '?')

            scores = h.get('scores', {})
            score_lines = '\n'.join([
                f"  近走成績:  {self._bar(scores.get('form', 0))}  {scores.get('form', 0):.0f}",
                f"  距離適性:  {self._bar(scores.get('distance', 0))}  {scores.get('distance', 0):.0f}",
                f"  馬場適性:  {self._bar(scores.get('surface', 0))}  {scores.get('surface', 0):.0f}",
                f"  騎手評価:  {self._bar(scores.get('jockey', 0))}  {scores.get('jockey', 0):.0f}",
                f"  血統適性:  {self._bar(scores.get('bloodline', 0))}  {scores.get('bloodline', 0):.0f}",
                f"  コース実績: {self._bar(scores.get('venue', 0))}  {scores.get('venue', 0):.0f}",
            ])

            reasons = h.get('reasons', [])
            reason_text = '\n'.join(f'  ◆ {r}' for r in reasons)

            # 過去成績（直近3戦）
            history_lines = ''
            for rec in h.get('history', [])[:3]:
                date = rec.get('date', '')
                rv = rec.get('venue', '')
                dist = rec.get('distance', '')
                surf = rec.get('surface', '')
                finish = rec.get('finish', '?')
                num = rec.get('num_horses', '?')
                history_lines += f'\n  {date} {rv} {surf}{dist}m → {finish}/{num}着'

            color = 'gold1' if rank == 1 else ('grey70' if rank == 2 else 'dark_orange')
            content = (
                f'[bold {color}]{medal} {name}[/bold {color}]'
                f'  馬番[bold]{umaban}[/bold]（枠{waku}）\n'
                f'騎手: [bold]{jockey}[/bold]  '
                f'総合スコア: [bold {color}]{score:.1f}[/bold {color}]\n\n'
                f'[cyan]■ スコア内訳[/cyan]\n{score_lines}\n\n'
                f'[cyan]■ 推奨理由[/cyan]\n{reason_text}'
            )
            if history_lines:
                content += f'\n\n[cyan]■ 直近成績[/cyan]{history_lines}'

            panels.append(Panel(
                content,
                border_style=color,
                padding=(0, 1),
                width=60,
            ))

        console.print(Columns(panels, equal=False, expand=False))
        console.print()
        console.print('[dim]※ 本予想はデータ分析によるものであり、投票の最終判断はご自身でお願いします。[/dim]')
        console.print()

    @staticmethod
    def _bar(score: float, width: int = 10) -> str:
        """スコアを簡易バーグラフに変換"""
        filled = round(score / 100 * width)
        if score >= 70:
            color = 'green'
        elif score >= 50:
            color = 'yellow'
        else:
            color = 'red'
        bar = '#' * filled + '-' * (width - filled)
        return f'[{color}]{bar}[/{color}]'
