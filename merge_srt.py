import subprocess
from datetime import timedelta
from datetime import datetime
import argparse
import os, re
from math import floor

# ---- 設定 ----
FILE_LIST = "file_list.txt"     # ffmpeg用の動画リスト
LABEL = "sea_turtle"            # 任意ラベル（必要に応じて変更）
# 出力SRT名は --output 指定、または対象日付 + LABEL から決定する
# ----------------

tc_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")  # HH:MM:SS,mmm or HH:MM:SS.mmm

# --- DJI SRTの本文から欲しい項目を抜き出すための正規表現（できるだけ頑健に） ---
re_lat = re.compile(r"\b(?:lat|latitude)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", re.I)
re_lng = re.compile(r"\b(?:lng|lon|long|longitude)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", re.I)
re_gps = re.compile(r"\bGPS\s*[:=]\s*([+-]?\d+(?:\.\d+)?)[,\s]+([+-]?\d+(?:\.\d+)?)", re.I)
re_rel = re.compile(r"\brel[_\s-]?alt\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", re.I)
re_abs = re.compile(r"\babs[_\s-]?alt\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", re.I)
re_dt  = re.compile(r"\b(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?)\b")

def extract_yyyymmdd_from_path(path: str) -> str:
    """
    パス/ファイル名から YYYYMMDD を抽出する。
    例: DJI_20250917172258_0138_D.MP4 -> 20250917
    優先: 14桁タイムスタンプ(YYYYMMDDHHMMSS)の先頭8桁→8桁のみ→パス全体を再検索
    見つからなければ例外
    """
    base = os.path.basename(path)
    # 14桁（YYYYMMDDHHMMSS）の先頭8桁
    m = re.search(r'(?<!\d)((?:19|20)\d{6})\d{6}', base)
    if m:
        return m.group(1)
    # 単独8桁（YYYYMMDD）
    m = re.search(r'(?<!\d)((?:19|20)\d{6})(?!\d)', base)
    if m:
        return m.group(1)
    # 念のためフルパスでも探す
    m = re.search(r'(?<!\d)((?:19|20)\d{6})\d{6}', path)
    if m:
        return m.group(1)
    m = re.search(r'(?<!\d)((?:19|20)\d{6})(?!\d)', path)
    if m:
        return m.group(1)
    raise SystemExit(f"先頭動画のファイル名からYYYYMMDDを抽出できませんでした: {path}")

def parse_timecode(tc: str) -> timedelta:
    m = tc_re.search(tc.strip())
    if not m:
        raise ValueError(f"Invalid timecode: {tc!r}")
    h, mi, s, ms = map(int, m.groups())
    return timedelta(hours=h, minutes=mi, seconds=s, milliseconds=ms)

def format_timecode(td: timedelta) -> str:
    # 0未満は0に丸め
    total_ms = max(0, int(round(td.total_seconds() * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    mi = total_m % 60
    h = total_m // 60
    return f"{h:02}:{mi:02}:{s:02},{ms:03}"

def format_hms(td: timedelta) -> str:
    # 本文の日時が取れないときのフォールバック表示（T+HH:MM:SS）
    total_s = max(0, int(td.total_seconds()))
    s = total_s % 60
    total_m = total_s // 60
    mi = total_m % 60
    h = total_m // 60
    return f"T+{h:02}:{mi:02}:{s:02}"

def get_duration_sec(path: str) -> float:
    # 秒（float）。取得失敗時は0を返す
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        return float(res.stdout.strip())
    except Exception:
        return 0.0

def find_srt_for_video(vpath: str, ymd: str | None = None) -> str | None:
    if ymd and extract_yyyymmdd_from_path(vpath) != ymd:
        return None

    base, _ = os.path.splitext(vpath)
    cand1 = base + ".SRT"
    cand2 = base + ".srt"
    if os.path.exists(cand1) and (not ymd or extract_yyyymmdd_from_path(cand1) == ymd):
        return cand1
    if os.path.exists(cand2) and (not ymd or extract_yyyymmdd_from_path(cand2) == ymd):
        return cand2
    return None

def read_file_list(file_list_path: str) -> list[str]:
    videos = []
    with open(file_list_path, "r", encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln.startswith("file "): continue
            # file 'path' / file "path" に対応
            path = ln.split("file ", 1)[1].strip().strip("'").strip('"')
            videos.append(path)
    return videos

def extract_fields_from_block_text(text: str):
    """
    DJI系SRT本文から日時/緯度/経度/rel_alt/abs_alt を抜き出す。
    ・lat/lng が無ければ GPS: {lat}, {lng} 形式をフォールバック
    ・日時が取れなければ None を返す（のちほどT+HH:MM:SSで補う）
    戻り値: (dt_str or None, lat or None, lng or None, rel or None, abs or None)
    """
    dt = None
    mdt = re_dt.search(text)
    if mdt:
        dt = round_datetime_to_sec(mdt.group(1))

    lat = None
    mlat = re_lat.search(text)
    if mlat:
        lat = mlat.group(1)

    lng = None
    mlng = re_lng.search(text)
    if mlng:
        lng = mlng.group(1)

    # GPS: a, b 形式のフォールバック
    if (lat is None or lng is None):
        mgps = re_gps.search(text)
        if mgps:
            if lat is None: lat = mgps.group(1)
            if lng is None: lng = mgps.group(2)

    rel = None
    mrel = re_rel.search(text)
    if mrel:
        rel = mrel.group(1)

    abs_ = None
    mabs = re_abs.search(text)
    if mabs:
        abs_ = mabs.group(1)

    return dt, lat, lng, rel, abs_

def build_payload_line(dt_str: str, lat: str | None, lng: str | None, rel: str | None, abs_: str | None) -> str:
    # 欠損はNAで埋める（単位は元のまま数値のみ想定）
    return f"{dt_str} | lat:{lat or 'NA'} | lng:{lng or 'NA'} | rel_alt:{rel or 'NA'} | abs_alt:{abs_ or 'NA'}\n"

def merge_srts(videos: list[str], output_srt: str, ymd: str | None = None):
    offset = timedelta(0)
    idx = 1  # SRTの通し番号
    out_lines: list[str] = []

    # すでに1秒キューを出した「連結後の秒」を覚えておく集合（重複秒スキップ）
    emitted_seconds: set[int] = set()

    for v in videos:
        if ymd and extract_yyyymmdd_from_path(v) != ymd:
            print(f"⚠️ 指定日付ではないためスキップ: {v}")
            continue

        dur = get_duration_sec(v)
        srt = find_srt_for_video(v, ymd)
        if not srt:
            print(f"⚠️ SRTなし: {v}")
            offset += timedelta(seconds=dur)
            continue

        with open(srt, "r", encoding="utf-8", errors="replace") as f:
            block = []

            def flush_block(block):
                nonlocal idx, out_lines
                if len(block) >= 2 and "-->" in block[1]:
                    timing = block[1].strip()
                    start_s, end_s = [x.strip() for x in timing.split("-->")]
                    start_td = parse_timecode(start_s) + offset

                    # 1秒間隔に間引き：開始をfloor、長さは1秒固定
                    qsec = int(floor(start_td.total_seconds()))
                    if qsec in emitted_seconds:
                        return
                    emitted_seconds.add(qsec)
                    qstart = timedelta(seconds=qsec)
                    qend = qstart + timedelta(seconds=1)

                    # 本文から必要項目だけを抽出
                    body_text = " ".join([ln.strip() for ln in block[2:]])
                    dt, lat, lng, rel, abs_ = extract_fields_from_block_text(body_text)
                    dt_out = dt if dt else format_hms(start_td)  # 本文に日時が無ければ T+HH:MM:SS を表示

                    # 出力
                    out_lines.append(f"{idx}\n")
                    out_lines.append(f"{format_timecode(qstart)} --> {format_timecode(qend)}\n")
                    out_lines.append(build_payload_line(dt_out, lat, lng, rel, abs_))
                    out_lines.append("\n")
                    idx += 1

            for line in f:
                if line.strip() == "":  # ブロック終端
                    if block:
                        flush_block(block)
                        block = []
                    else:
                        continue
                else:
                    block.append(line)

            # ファイル末尾に空行がなかった場合、残りのブロックを処理
            if block:
                flush_block(block)

        offset += timedelta(seconds=dur)

    with open(output_srt, "w", encoding="utf-8") as w:
        w.writelines(out_lines)
    print(f"✅ 結合完了: {output_srt}（計 {idx-1} キュー, 本文は日時/lat/lng/rel_alt/abs_altのみ）")

def round_datetime_to_sec(dt_str: str) -> str:
    """
    'YYYY-MM-DD HH:MM:SS(.sss)' または 'YYYY-MM-DDTHH:MM:SS(.sss)' を受け取り、
    秒未満を四捨五入して 'YYYY-MM-DD HH:MM:SS' を返す。
    解析できない場合は元文字列の小数部を落として返す。
    """
    s = dt_str.replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.microsecond >= 500_000:
                dt = dt.replace(microsecond=0) + timedelta(seconds=1)
            else:
                dt = dt.replace(microsecond=0)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    # フォールバック：小数点があれば切り捨て
    return s.split(".")[0]

def parse_args():
    p = argparse.ArgumentParser(description="file_list.txt の動画に対応するDJI SRTを結合する")
    p.add_argument("--file-list", default=FILE_LIST, help="ffmpeg concat用のfile_list.txt")
    p.add_argument("--ymd", default="", help="結合対象の日付 YYYYMMDD")
    p.add_argument("--output", default="", help="出力SRT名")
    return p.parse_args()

def main():
    args = parse_args()
    videos = read_file_list(args.file_list)
    if not videos:
        raise SystemExit(f"file_list から動画が見つかりませんでした: {args.file_list}")

    date_str = args.ymd or extract_yyyymmdd_from_path(videos[0])
    target_videos = [v for v in videos if extract_yyyymmdd_from_path(v) == date_str]
    if not target_videos:
        raise SystemExit(f"指定日付の動画が見つかりませんでした: {date_str}")

    output_srt = args.output or f"{date_str}_{LABEL}.srt"

    merge_srts(target_videos, output_srt, date_str)

if __name__ == "__main__":
    main()
