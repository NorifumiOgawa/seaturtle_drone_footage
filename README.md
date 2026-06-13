# seaturtle_drone_footage

[日本語](README.ja.md)

Scripts for processing sea turtle drone footage.

This repository tracks only scripts and documentation. Raw footage, SRT files, extracted images, and the working `file_list.txt` are intentionally not tracked by Git.

## Scripts

- `merge.sh`
  - Finds DJI MP4 files for a given date on an SD card and concatenates them into one MP4.
  - After the MP4 merge succeeds, it merges the matching SRT files with `merge_srt.py`.
- `merge_srt.py`
  - Reads `file_list.txt` and finds `.SRT` / `.srt` files with the same base names as the listed videos.
  - Normalizes each subtitle cue body to date/time, latitude, longitude, relative altitude, and absolute altitude.
- `timestamp.py`
  - Generates a timestamp list and same-day sequence labels for sea turtle thumbnail images, intended for the description of a video uploaded to YouTube.
  - Reads image filenames in the `YYYYMMDD{a-z}hhmm.jpg` format.

## Requirements

- macOS / Linux shell
- `python3`
- `ffmpeg`
- `ffprobe`

On macOS with Homebrew:

```sh
brew install ffmpeg
```

Check the installed tools:

```sh
python3 --version
ffmpeg -version
ffprobe -version
```

## Directory Assumptions

By default, videos are searched under the SD card path below.

```text
/Volumes/SDCARD256GB/DCIM
```

The target MP4 filenames should follow the DJI date pattern.

```text
DJI_YYYYMMDD*.MP4
```

Each SRT file must be in the same directory as its MP4 and use the same base name.

```text
DJI_20260612074548_0241_D.MP4
DJI_20260612074548_0241_D.SRT
```

## Setup

Clone the repository.

```sh
git clone git@github.com:NorifumiOgawa/seaturtle_drone_footage.git
cd seaturtle_drone_footage
```

Make the shell script executable if needed.

```sh
chmod +x merge.sh
```

## Merge MP4 and SRT

If the SD card is mounted at the default path:

```sh
sh merge.sh -ymd 20260612
```

Output:

```text
20260612_sea_turtle.mp4
20260612_sea_turtle.srt
```

If the SD card or source directory is elsewhere:

```sh
sh merge.sh -ymd 20260612 -root /path/to/DCIM
```

To specify the output filename:

```sh
sh merge.sh -ymd 20260612 -root /path/to/DCIM -o 20260612_sea_turtle.mp4
```

When `-o` is specified, the SRT is written with the same base name as the MP4.

```text
custom_name.mp4
custom_name.srt
```

## Merge SRT Only

`merge_srt.py` reads `file_list.txt`. In normal use, `merge.sh` creates this file automatically, so running `merge_srt.py` directly is usually unnecessary.

If you run it directly, prepare `file_list.txt` first.

```text
file '/Volumes/SDCARD256GB/DCIM/DJI_001/DJI_20260612074548_0241_D.MP4'
file '/Volumes/SDCARD256GB/DCIM/DJI_001/DJI_20260612074735_0242_D.MP4'
```

Example:

```sh
python3 merge_srt.py --ymd 20260612 --output 20260612_sea_turtle.srt
```

## Create Image Timestamp List

`timestamp.py` generates a list for the description field of a video uploaded to YouTube. It turns thumbnail filenames for individual sea turtles into video timestamps and same-day sequence labels such as `a`, `b`, and `c`.

For image filenames like these:

```text
20260612a0032.jpg
20260612b0258.jpg
```

Print the list to standard output.

```sh
python3 timestamp.py --ymd 20260612
```

Target a specific directory.

```sh
python3 timestamp.py -r ./20260612 --ymd 20260612
```

Save the list to a file.

```sh
python3 timestamp.py -r ./20260612 --ymd 20260612 -o timestamps.txt
```

## Notes

- `merge.sh` creates or overwrites the working `file_list.txt` whenever it runs.
- `merge.sh` merges only the main video stream and audio, if present. DJI auxiliary streams and metadata streams are not included in the output MP4.
- Large MP4, JPG, and SRT files are not tracked by Git. Store them on external storage or another backup destination as needed.
