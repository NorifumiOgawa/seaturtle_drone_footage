#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
指定ディレクトリ配下から、ファイル名形式 YYYYMMDD{a-z}hhmm.jpg(JPG) を再帰検索し、
古い順（同日内は経過時間の小さい順）に並べて
「hh:mm YYYYMMDD{a-z} / 」の一覧を出力します。

使い方:
  python timestamp.py
  python timestamp.py -r /path/to
  python timestamp.py -o list.txt
  python timestamp.py --ymd 20250901
"""

import argparse
import re
from pathlib import Path

# 拡張子は大文字小文字どちらもOK
PAT = re.compile(r'^(?P<ymd>\d{8})(?P<letter>[a-z])(?P<hhmm>\d{4})\.(?i:jpg)$')

def parse_args():
    p = argparse.ArgumentParser(description="画像ファイル名を hh:mm YYYYMMDD{a-z} / 形式に整形して一覧出力する")
    p.add_argument('-r', '--root', default='.', help='検索ルート（デフォルト: カレントディレクトリ）')
    p.add_argument('-o', '--output', default='', help='出力ファイルパス（省略時は標準出力）')
    p.add_argument('--ymd', default='', help='YYYYMMDD で特定日付のみを抽出（任意）')
    return p.parse_args()

def main():
    args = parse_args()
    root = Path(args.root)

    if not root.exists():
        raise SystemExit(f"検索ルートが存在しません: {root}")

    # 再帰的に *.jpg, *.JPG を収集
    candidates = list(root.rglob('*.jpg')) + list(root.rglob('*.JPG'))

    rows = []
    for p in candidates:
        m = PAT.match(p.name)
        if not m:
            continue
        ymd = m.group('ymd')
        letter = m.group('letter')
        hhmm = m.group('hhmm')

        if args.ymd and ymd != args.ymd:
            continue

        hh = hhmm[:2]
        mm = hhmm[2:]

        # 経過時間（分）でソート。分が60以上なら除外（必要ならここを許可に変更）
        try:
            h = int(hh)
            m = int(mm)
        except ValueError:
            continue
        if not (0 <= m < 60):
            # もし "mm>=60" も許可したいなら、以下2行を消して
            # total_minutes = h * 60 + m としてそのまま通してください
            continue

        total_minutes = h * 60 + m
        display = f"{hh}:{mm} {ymd}{letter} / "
        # ソートキー: (日付, 総分, レター) → 同じ経過時間の時はレターで安定化
        rows.append(((ymd, total_minutes, letter), display))

    # 古い順にソート
    rows.sort(key=lambda x: x[0])

    lines = [disp for _, disp in rows]

    if args.output:
        out_path = Path(args.output)
        out_path.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')
        print(f"書き出し完了: {out_path}（{len(lines)} 行）")
    else:
        print('\n'.join(lines))

if __name__ == '__main__':
    main()
