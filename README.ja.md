# seaturtle_drone_footage

[English](README.md)

ウミガメのドローン撮影動画を処理するためのスクリプト集です。

このリポジトリではスクリプトとREADMEのみを管理します。撮影動画、SRT、画像、作業用の `file_list.txt` はGit管理しません。

## Scripts

- `merge.sh`
  - SDカード内の指定日付の DJI MP4 を検索し、1本のMP4に結合します。
  - 結合後、対応する同名SRTを `merge_srt.py` で結合します。
- `merge_srt.py`
  - `file_list.txt` にある動画と同名の `.SRT` / `.srt` を探して結合します。
  - SRT本文は日時、緯度、経度、相対高度、絶対高度だけに整理します。
- `timestamp.py`
  - YouTubeにアップロードした動画の概要欄に掲載するための、各個体のサムネイルを抜き出したタイムスタンプとその日の連番を作ります。
  - `YYYYMMDD{a-z}hhmm.jpg` 形式の画像ファイル名から、撮影タイムスタンプ一覧を作ります。

## Requirements

- macOS / Linux shell
- `python3`
- `ffmpeg`
- `ffprobe`

macOSでHomebrewを使う場合:

```sh
brew install ffmpeg
```

動作確認:

```sh
python3 --version
ffmpeg -version
ffprobe -version
```

## Directory Assumptions

デフォルトでは、SDカードの動画を以下から探します。

```text
/Volumes/SDCARD256GB/DCIM
```

対象ファイル名は DJI の日付付きMP4です。

```text
DJI_YYYYMMDD*.MP4
```

SRTは各MP4と同じ場所に、同じベース名で存在する必要があります。

```text
DJI_20260612074548_0241_D.MP4
DJI_20260612074548_0241_D.SRT
```

## Setup

リポジトリを取得します。

```sh
git clone git@github.com:NorifumiOgawa/seaturtle_drone_footage.git
cd seaturtle_drone_footage
```

必要に応じて実行権限を付けます。

```sh
chmod +x merge.sh
```

## Merge MP4 and SRT

SDカードがデフォルトパスにマウントされている場合:

```sh
sh merge.sh -ymd 20260612
```

出力:

```text
20260612_sea_turtle.mp4
20260612_sea_turtle.srt
```

SDカードや素材の場所が違う場合:

```sh
sh merge.sh -ymd 20260612 -root /path/to/DCIM
```

出力ファイル名を指定する場合:

```sh
sh merge.sh -ymd 20260612 -root /path/to/DCIM -o 20260612_sea_turtle.mp4
```

`-o` を指定した場合、SRTはMP4と同じベース名で出力されます。

```text
custom_name.mp4
custom_name.srt
```

## Merge SRT Only

`merge_srt.py` は `file_list.txt` を読みます。通常は `merge.sh` が自動生成するため単独実行は不要です。

単独で実行する場合は、先に `file_list.txt` を用意します。

```text
file '/Volumes/SDCARD256GB/DCIM/DJI_001/DJI_20260612074548_0241_D.MP4'
file '/Volumes/SDCARD256GB/DCIM/DJI_001/DJI_20260612074735_0242_D.MP4'
```

実行例:

```sh
python3 merge_srt.py --ymd 20260612 --output 20260612_sea_turtle.srt
```

## Create Image Timestamp List

`timestamp.py` は、YouTubeにアップロードした動画の概要欄に掲載するための一覧を生成します。各個体のサムネイルを抜き出した時刻をタイムスタンプにし、同じ日の中で `a`, `b`, `c` のような連番も併せて出力します。

画像ファイル名が以下の形式の場合:

```text
20260612a0032.jpg
20260612b0258.jpg
```

一覧を標準出力に表示します。

```sh
python3 timestamp.py --ymd 20260612
```

特定ディレクトリを対象にする場合:

```sh
python3 timestamp.py -r ./20260612 --ymd 20260612
```

ファイルに保存する場合:

```sh
python3 timestamp.py -r ./20260612 --ymd 20260612 -o timestamps.txt
```

## Notes

- `merge.sh` は実行時に作業用の `file_list.txt` を作成または上書きします。
- `merge.sh` はメイン映像と音声のみを結合し、DJI MP4内の補助ストリームやメタデータストリームは出力に含めません。
- 大きなMP4やJPG、SRTはGit管理対象外です。必要に応じて外部ストレージや別のバックアップ先で管理してください。
