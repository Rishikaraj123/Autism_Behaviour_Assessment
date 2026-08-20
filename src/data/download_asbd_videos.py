from pathlib import Path
import subprocess
import pandas as pd
import re
import time
import random


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# ============================================================
# EXCEL FILE
# ============================================================

EXCEL_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "asbd"
    / "asbd.xlsx"
)


# ============================================================
# VIDEO DIRECTORY
# ============================================================

VIDEO_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "asbd"
    / "videos"
)


# ============================================================
# OUTPUT / LOG DIRECTORY
# ============================================================

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "asbd"
)


DOWNLOAD_LOG = (
    OUTPUT_DIR
    / "asbd_download_log.csv"
)


# ============================================================
# COOKIE FILE
# ============================================================

COOKIE_FILE = (
    PROJECT_ROOT
    / "www.youtube.com_cookies.txt"
)


# ============================================================
# CREATE DIRECTORIES
# ============================================================

VIDEO_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# CHECK REQUIRED FILES
# ============================================================

if not EXCEL_FILE.exists():

    raise FileNotFoundError(
        "ASBD Excel file was not found:\n"
        f"{EXCEL_FILE}"
    )


if not COOKIE_FILE.exists():

    raise FileNotFoundError(
        "YouTube cookie file was not found:\n"
        f"{COOKIE_FILE}"
    )


# ============================================================
# LOAD EXCEL
# ============================================================

print("=" * 70)
print("ESBD VIDEO DOWNLOAD")
print("=" * 70)

print(
    "\nReading Excel file:"
)

print(EXCEL_FILE)


df = pd.read_excel(
    EXCEL_FILE
)


print(
    f"\nTotal Excel rows: {len(df)}"
)


# ============================================================
# CLEAN COLUMN NAMES
# ============================================================

df.columns = (
    df.columns
    .astype(str)
    .str.strip()
)


print(
    "\nColumns found:"
)

for column in df.columns:

    print(
        f"  - {column}"
    )


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [
    "Source",
    "Video",
    "URL"
]


missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]


if missing_columns:

    raise ValueError(
        "\nMissing required columns:\n"
        + "\n".join(
            f"  - {column}"
            for column in missing_columns
        )
    )


# ============================================================
# CLEAN IMPORTANT COLUMNS
# ============================================================

df["Source"] = (
    df["Source"]
    .fillna("")
    .astype(str)
    .str.strip()
)

df["Video"] = (
    df["Video"]
    .fillna("")
    .astype(str)
    .str.strip()
)

df["URL"] = (
    df["URL"]
    .fillna("")
    .astype(str)
    .str.strip()
)


# ============================================================
# SHOW SOURCE COUNTS
# ============================================================

print("\nSource distribution:")

print(
    df["Source"]
    .str.upper()
    .value_counts()
)


# ============================================================
# KEEP ONLY ESBD
# ============================================================

esbd = df[
    df["Source"]
    .str.upper()
    == "ESBD"
].copy()


print(
    f"\nESBD records: {len(esbd)}"
)


# ============================================================
# REMOVE EMPTY URLs
# ============================================================

before_url_filter = len(esbd)


esbd = esbd[
    esbd["URL"] != ""
].copy()


print(
    f"Records with URLs: {len(esbd)}"
)


print(
    f"Records removed because URL was empty: "
    f"{before_url_filter - len(esbd)}"
)


# ============================================================
# REMOVE UNAVAILABLE VIDEOS
# ============================================================

if "Availability" in esbd.columns:

    availability = (
        esbd["Availability"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    unavailable_mask = (
        availability == "unavailable"
    )

    unavailable_count = (
        unavailable_mask.sum()
    )

    esbd = esbd[
        ~unavailable_mask
    ].copy()

else:

    unavailable_count = 0


print(
    f"Unavailable videos skipped: "
    f"{unavailable_count}"
)


# ============================================================
# EXTRACT YOUTUBE ID
# ============================================================

def extract_youtube_id(url):

    match = re.search(
        r"(?:v=|youtu\.be/|youtube\.com/shorts/)"
        r"([A-Za-z0-9_-]{6,})",
        url
    )

    if match:

        return match.group(1)

    return ""


esbd["youtube_id"] = (
    esbd["URL"]
    .apply(extract_youtube_id)
)


# ============================================================
# REMOVE INVALID URLs
# ============================================================

invalid_count = (
    esbd["youtube_id"] == ""
).sum()


esbd = esbd[
    esbd["youtube_id"] != ""
].copy()


print(
    f"Invalid YouTube URLs skipped: "
    f"{invalid_count}"
)


# ============================================================
# REMOVE DUPLICATE YOUTUBE SOURCES
# ============================================================

duplicate_count = (
    esbd["youtube_id"]
    .duplicated()
    .sum()
)


print(
    f"Duplicate YouTube sources: "
    f"{duplicate_count}"
)


# ============================================================
# KEEP ONE PHYSICAL DOWNLOAD PER SOURCE
# ============================================================

sources = (
    esbd
    .drop_duplicates(
        subset=["youtube_id"]
    )
    .copy()
)


# Reset index so progress shows 1/total correctly
sources = sources.reset_index(
    drop=True
)


print(
    f"Unique ESBD source videos to download: "
    f"{len(sources)}"
)


# ============================================================
# DOWNLOAD RESULTS
# ============================================================

results = []


# ============================================================
# DOWNLOAD EACH VIDEO
# ============================================================

for index, row in sources.iterrows():

    youtube_id = row["youtube_id"]

    url = row["URL"]

    esbd_video = row["Video"]


    print("\n" + "=" * 70)

    print(
        f"[{index + 1}/{len(sources)}]"
    )

    print(
        f"ESBD Video: {esbd_video}"
    )

    print(
        f"YouTube ID: {youtube_id}"
    )

    print(
        f"URL: {url}"
    )


    # ========================================================
    # OUTPUT FILE
    # ========================================================

    output_file = (
        VIDEO_DIR
        / f"{youtube_id}.mp4"
    )


    # ========================================================
    # SKIP EXISTING FILE
    # ========================================================

    if output_file.exists():

        print(
            "File already exists. Skipping."
        )

        results.append(
            {
                "youtube_id": youtube_id,
                "esbd_video": esbd_video,
                "url": url,
                "status": "already_exists",
                "file": str(output_file),
                "error": ""
            }
        )

        continue


    # ========================================================
    # YT-DLP COMMAND
    # ========================================================

    command = [
        "yt-dlp",

        "--ignore-config",

        "--cookies",
        str(COOKIE_FILE),

        "--no-overwrites",

        # Best MP4 video + M4A audio
        "-f",
        "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b",

        # Final output must be MP4
        "--merge-output-format",
        "mp4",

        # Retry individual network requests
        "--retries",
        "3",

        "--fragment-retries",
        "3",

        # Output filename
        "-o",
        str(
            VIDEO_DIR
            / f"{youtube_id}.%(ext)s"
        ),

        url
    ]


    # ========================================================
    # DOWNLOAD RETRIES
    # ========================================================

    success = False

    last_error = ""


    for attempt in range(1, 4):

        print(
            f"\nDownload attempt "
            f"{attempt}/3"
        )


        try:

            process = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=600
            )


            if process.returncode == 0:

                print(
                    "\nDOWNLOAD STATUS: SUCCESS"
                )

                success = True

                break


            else:

                last_error = (
                    process.stderr.strip()
                    if process.stderr
                    else "Unknown yt-dlp error"
                )

                print(
                    "\nDOWNLOAD STATUS: FAILED"
                )

                print(
                    last_error[-1000:]
                )


        except subprocess.TimeoutExpired:

            last_error = (
                "Download exceeded "
                "600 seconds"
            )

            print(
                "\nDOWNLOAD STATUS: TIMEOUT"
            )


        except Exception as error:

            last_error = str(error)

            print(
                "\nDOWNLOAD STATUS: ERROR"
            )

            print(
                last_error
            )


        if attempt < 3:

            delay = (
                10 * attempt
            )

            print(
                f"\nRetrying in "
                f"{delay} seconds..."
            )

            time.sleep(delay)


    # ========================================================
    # STORE RESULT
    # ========================================================

    if success:

        results.append(
            {
                "youtube_id": youtube_id,
                "esbd_video": esbd_video,
                "url": url,
                "status": "downloaded",
                "file": str(output_file),
                "error": ""
            }
        )

    else:

        results.append(
            {
                "youtube_id": youtube_id,
                "esbd_video": esbd_video,
                "url": url,
                "status": "failed",
                "file": "",
                "error": last_error
            }
        )


    # ========================================================
    # RANDOM DELAY
    # ========================================================

    delay = random.randint(
        3,
        6
    )

    print(
        f"\nWaiting {delay} seconds..."
    )

    time.sleep(delay)


# ============================================================
# SAVE DOWNLOAD LOG
# ============================================================

results_df = pd.DataFrame(
    results
)


results_df.to_csv(
    DOWNLOAD_LOG,
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 70)

print(
    "ESBD DOWNLOAD COMPLETE"
)

print("=" * 70)


print(
    f"\nUnique ESBD sources attempted: "
    f"{len(sources)}"
)


print(
    f"Successfully downloaded: "
    f"{(
        results_df["status"]
        == "downloaded"
    ).sum()}"
)


print(
    f"Already existed: "
    f"{(
        results_df["status"]
        == "already_exists"
    ).sum()}"
)


print(
    f"Failed: "
    f"{(
        results_df["status"]
        == "failed"
    ).sum()}"
)


print(
    "\nVideos saved to:"
)

print(
    VIDEO_DIR
)


print(
    "\nDownload log:"
)

print(
    DOWNLOAD_LOG
)


print(
    "\nNo preprocessing was performed."
)

print(
    "No event segmentation was performed."
)

print(
    "No pose extraction was performed."
)

print(
    "No model training was performed."
)