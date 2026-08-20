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

ANALYSIS_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_video_availability_analysis.csv"
)

VIDEO_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "ssbd"
    / "videos"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
)

DOWNLOAD_LOG = (
    OUTPUT_DIR
    / "ssbd_download_log.csv"
)
# ============================================================
# SETTINGS
# ============================================================

MAX_RETRIES = 3

DOWNLOAD_TIMEOUT = 600

MIN_DELAY = 5

MAX_DELAY = 10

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
# CHECK INPUT FILE
# ============================================================

if not ANALYSIS_FILE.exists():

    raise FileNotFoundError(
        "Availability analysis file was not found:\n"
        f"{ANALYSIS_FILE}"
    )


# ============================================================
# LOAD VERIFIED AVAILABILITY DATA
# ============================================================

df = pd.read_csv(
    ANALYSIS_FILE
)

df["url"] = (
    df["url"]
    .fillna("")
    .astype(str)
    .str.strip()
)

df["video_id"] = (
    df["video_id"]
    .fillna("")
    .astype(str)
    .str.strip()
)

df["status"] = (
    df["status"]
    .fillna("")
    .astype(str)
    .str.strip()
)


# ============================================================
# KEEP ONLY ACCESSIBLE SOURCES
# ============================================================

accessible = df[
    df["status"] == "accessible"
].copy()
# ============================================================
# REMOVE EMPTY URLS
# ============================================================

accessible = accessible[
    accessible["url"] != ""
].copy()

# ============================================================
# REMOVE DUPLICATE SOURCE URLS
# ============================================================

source_records = []

for url, group in accessible.groupby("url"):

    ssbd_ids = sorted(
        group["video_id"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    first_row = group.iloc[0]

    categories = []

    if "behaviour_categories" in group.columns:

        for value in group["behaviour_categories"]:

            if pd.notna(value):

                value = str(value).strip()

                if value != "":
                    categories.append(value)

    source_records.append(
        {
            "url": url,
            "ssbd_video_ids": ";".join(ssbd_ids),
            "category": ";".join(
                sorted(
                    set(categories)
                )
            ),
            "expected_duration": first_row.get(
                "duration",
                ""
            )
        }
    )


sources = pd.DataFrame(
    source_records
)

# ============================================================
# STARTING SUMMARY
# ============================================================

print("=" * 70)
print("SSBD VIDEO DOWNLOAD")
print("=" * 70)

print(
    f"\nAccessible SSBD records: "
    f"{len(accessible)}"
)

print(
    f"Unique accessible source URLs: "
    f"{len(sources)}"
)

print(
    f"\nVideos will be downloaded to:"
)

print(VIDEO_DIR)


# ============================================================
# DOWNLOAD RESULTS
# ============================================================

results = []


# ============================================================
# DOWNLOAD EACH SOURCE
# ============================================================

for index, row in sources.iterrows():

    url = row["url"]
    ssbd_ids = row["ssbd_video_ids"]

    print("\n" + "=" * 70)

    print(
        f"[{index + 1}/{len(sources)}]"
    )

    print(
        f"SSBD ID(s): {ssbd_ids}"
    )

    print(
        f"URL: {url}"
    )


    # --------------------------------------------------------
    # Extract YouTube ID
    # --------------------------------------------------------

    youtube_match = re.search(
        r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{6,})",
        url
    )

    if youtube_match:

        youtube_id = youtube_match.group(1)

    else:

        youtube_id = (
            f"unknown_{index + 1:03d}"
        )


    # --------------------------------------------------------
    # Output filename
    # --------------------------------------------------------

    output_file = (
        VIDEO_DIR
        / f"{youtube_id}.mp4"
    )


    # --------------------------------------------------------
    # Skip already downloaded file
    # --------------------------------------------------------

    if (
        output_file.exists()
        and output_file.stat().st_size > 0
    ):

        print(
            "File already exists. Skipping."
        )

        results.append(
            {
                "youtube_id": youtube_id,
                "ssbd_video_ids": ssbd_ids,
                "url": url,
                "status": "already_exists",
                "file": str(output_file),
                "file_size_bytes": output_file.stat().st_size,
                "error": ""
            }
        )

        continue


    # --------------------------------------------------------
    # yt-dlp command
    # --------------------------------------------------------

    command = [
        "yt-dlp",

        # Do not use personal configuration files.
        "--ignore-config",
        "--cookies",
        str(
        PROJECT_ROOT
        / "www.youtube.com_cookies.txt"
        ),
        # Keep downloaded filename deterministic.
        "--no-overwrites",

        # Prefer a single MP4 file.
        # This avoids requiring a separate
        # video/audio merge for the first acquisition.
        "-f",
        "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b",

        "--merge-output-format",
        "mp4",
        "--retries",
        "3",

        "--fragment-retries",
        "3",
        # Save directly into the videos folder.
        "-o",
        str(
            VIDEO_DIR
            / f"{youtube_id}.%(ext)s"
        ),

        url
    ]


    # --------------------------------------------------------
    # DOWNLOAD WITH RETRIES
    # --------------------------------------------------------

    success = False

    last_error = ""


    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        print(
            f"\nDownload attempt "
            f"{attempt}/{MAX_RETRIES}"
        )


        try:

            process = subprocess.run(

                command,

                capture_output=True,

                text=True,

                encoding="utf-8",

                errors="replace",

                timeout=DOWNLOAD_TIMEOUT
            )


            # ------------------------------------------------
            # Check actual output file
            # ------------------------------------------------

            if (
                process.returncode == 0
                and output_file.exists()
                and output_file.stat().st_size > 0
            ):

                print(
                    "\nDOWNLOAD STATUS: SUCCESS"
                )

                print(
                    f"File: {output_file}"
                )

                print(
                    f"Size: "
                    f"{output_file.stat().st_size / (1024 * 1024):.2f} MB"
                )

                results.append(
                    {
                        "youtube_id": youtube_id,
                        "ssbd_video_ids": ssbd_ids,
                        "url": url,
                        "status": "downloaded",
                        "file": str(output_file),
                        "file_size_bytes": output_file.stat().st_size,
                        "error": ""
                    }
                )

                success = True

                break


            # ------------------------------------------------
            # Download failed
            # ------------------------------------------------

            if process.stderr:

                last_error = (
                    process.stderr.strip()
                )

            else:

                last_error = (
                    "yt-dlp failed without "
                    "returning an error message."
                )


            print(
                "\nDOWNLOAD STATUS: FAILED"
            )

            print(
                last_error[-1500:]
            )


            # ------------------------------------------------
            # Retry delay
            # ------------------------------------------------

            if attempt < MAX_RETRIES:

                retry_delay = (
                    10 * attempt
                )

                print(
                    f"\nRetrying in "
                    f"{retry_delay} seconds..."
                )

                time.sleep(
                    retry_delay
                )


        except subprocess.TimeoutExpired:

            last_error = (
                f"Download exceeded "
                f"{DOWNLOAD_TIMEOUT} seconds."
            )

            print(
                "\nDOWNLOAD STATUS: TIMEOUT"
            )

            print(
                last_error
            )


            if attempt < MAX_RETRIES:

                retry_delay = (
                    10 * attempt
                )

                print(
                    f"\nRetrying in "
                    f"{retry_delay} seconds..."
                )

                time.sleep(
                    retry_delay
                )


        except Exception as error:

            last_error = str(error)

            print(
                "\nDOWNLOAD STATUS: ERROR"
            )

            print(
                last_error
            )

            break


    # --------------------------------------------------------
    # Record failure after all retries
    # --------------------------------------------------------

    if not success:

        results.append(
            {
                "youtube_id": youtube_id,
                "ssbd_video_ids": ssbd_ids,
                "url": url,
                "status": "failed",
                "file": "",
                "file_size_bytes": 0,
                "error": last_error
            }
        )


    # --------------------------------------------------------
    # Save progress after EVERY video
    # --------------------------------------------------------

    results_df = pd.DataFrame(
        results
    )

    results_df.to_csv(
        DOWNLOAD_LOG,
        index=False
    )


    # --------------------------------------------------------
    # Delay before next video
    # --------------------------------------------------------

    if index < len(sources) - 1:

        delay = random.randint(
            MIN_DELAY,
            MAX_DELAY
        )

        print(
            f"\nWaiting {delay} seconds "
            f"before next video..."
        )

        time.sleep(
            delay
        )


# ============================================================
# SAVE FINAL DOWNLOAD LOG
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
print("DOWNLOAD COMPLETE")
print("=" * 70)

print(
    f"\nUnique sources found: "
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
    f"\nDownload log:"
)

print(
    DOWNLOAD_LOG
)

print(
    "\nNo preprocessing was performed."
)

print(
    "No pose extraction was performed."
)

print(
    "No model training was performed."
)