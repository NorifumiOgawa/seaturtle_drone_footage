#!/bin/bash
# usage:
#   ./merge.sh -ymd 20250901 \
#     [-root /Volumes/SDCARD256GB/DCIM] \
#     [-o 20250901_sea_turtle.mp4]
#
# 1) DJI_YYYYMMDD*.MP4 をサブフォルダ含めて探索し古い順に並べて file_list.txt を作成
# 2) ffmpeg でメイン映像と音声のみを concat 結合
# 3) 成功したら merge_srt.py を実行（file_list.txt 内の動画に対応する同日付SRTのみ結合）

set -u

ymd=""
ROOT_DIR="/Volumes/SDCARD256GB/DCIM"
OUTPUT_NAME=""  # 空なら自動で "${ymd}_sea_turtle.mp4"
MERGE_SCRIPT="merge_srt.py"  # 同じディレクトリ or パス指定

# 引数パース
while [[ $# -gt 0 ]]; do
  case "$1" in
    -ymd) ymd="${2:-}"; shift 2 ;;
    -root) ROOT_DIR="${2:-}"; shift 2 ;;
    -o|--output) OUTPUT_NAME="${2:-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "$ymd" ]]; then
  echo "Usage: $0 -ymd YYYYMMDD [-root /path/to/DCIM] [-o output.mp4]" >&2
  exit 1
fi

if [[ ! -d "$ROOT_DIR" ]]; then
  echo "Not found: ROOT_DIR=$ROOT_DIR" >&2
  exit 1
fi

command -v ffmpeg >/dev/null 2>&1 || { echo "ffmpeg が見つかりません"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 が見つかりません"; exit 1; }

# 1) 対象ファイル検索（絶対パス・名前順＝時刻順でソート）
TMP_LIST_RAW="$(mktemp)"
find "$ROOT_DIR" -type f -name "DJI_${ymd}*.MP4" -print0 \
  | xargs -0 -I{} bash -c 'python3 - <<PY "{}"
import os,sys; print(os.path.abspath(sys.argv[1]))
PY' _ \
  | sort > "$TMP_LIST_RAW"

FILE_COUNT=$(wc -l < "$TMP_LIST_RAW" | tr -d ' ')
if [[ "$FILE_COUNT" -eq 0 ]]; then
  echo "対象ファイルが見つかりませんでした: $ROOT_DIR / DJI_${ymd}*.MP4" >&2
  rm -f "$TMP_LIST_RAW"
  exit 1
fi

# ffmpeg concat 用リスト file_list.txt を作る
OUT_LIST="file_list.txt"
> "$OUT_LIST"
while IFS= read -r f; do
  printf "file '%s'\n" "$f" >> "$OUT_LIST"
done < "$TMP_LIST_RAW"
rm -f "$TMP_LIST_RAW"

echo "対象 ${FILE_COUNT} 件を ${OUT_LIST} に書き出しました。"

# 2) ffmpeg で結合
out="${OUTPUT_NAME:-${ymd}_sea_turtle.mp4}"
echo "ffmpeg で結合中 → ${out}"
ffmpeg -hide_banner -loglevel error -stats \
  -f concat -safe 0 -i "$OUT_LIST" \
  -map 0:0 -map 0:a? -dn -sn -c copy "$out"

if [[ $? -ne 0 ]]; then
  echo "⚠️ ffmpeg 結合に失敗しました。" >&2
  exit 1
fi
echo "✅ ffmpeg 成功: ${out}"

# 3) merge_srt.py を実行（指定日付と動画名に対応するSRTを出力）
if [[ -f "$MERGE_SCRIPT" ]]; then
  echo "merge_srt.py を実行します…"
  output_srt="${out%.*}.srt"
  python3 "$MERGE_SCRIPT" --ymd "$ymd" --output "$output_srt"
  rc=$?
  if [[ $rc -ne 0 ]]; then
    echo "⚠️ merge_srt.py でエラーが発生しました（戻り値: $rc）" >&2
    exit $rc
  fi
  echo "✅ merge_srt.py 成功"
else
  echo "ℹ️ ${MERGE_SCRIPT} が見つからないため字幕統合はスキップしました。"
fi

echo "🎉 完了: ${out}"
