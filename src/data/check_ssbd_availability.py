from pathlib import Path
import subprocess
import json
import pandas as pd


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

URL_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_urls_from_pdf.txt"
)

ANNOTATION_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_video_metadata.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE = (
    OUTPUT_DIR
    / "ssbd_availability.csv"
)


# ============================================================
# LOAD URLS
# ============================================================

if not URL_FILE.exists():
    raise FileNotFoundError(
        f"URL file not found:\n{URL_FILE}"
    )

with open(
    URL_FILE,
    "r",
    encoding="utf-8"
) as file:

    urls = [
        line.strip()
        for line in file
        if line.strip()
    ]


print("=" * 70)
print("SSBD VIDEO AVAILABILITY CHECK")
print("=" * 70)

print(f"\nURLs to check: {len(urls)}")


# ============================================================
# CHECK EACH URL
# ============================================================

results = []

for index, url in enumerate(urls, start=1):

    print(
        f"\n[{index}/{len(urls)}] Checking:"
    )

    print(url)

    command = [
        "yt-dlp",
        "--no-download",
        "--skip-download",
        "--dump-single-json",
        "--no-warnings",
        "--ignore-config",
        url,
    ]

    try:

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60
        )

        stdout = process.stdout.strip()
        stderr = process.stderr.strip()

        if process.returncode == 0 and stdout:

            try:

                info = json.loads(stdout)

                results.append(
                    {
                        "url": url,
                        "status": "accessible",
                        "availability": info.get(
                            "availability",
                            ""
                        ),
                        "video_id": info.get(
                            "id",
                            ""
                        ),
                        "title": info.get(
                            "title",
                            ""
                        ),
                        "duration_sec": info.get(
                            "duration",
                            None
                        ),
                        "error": "",
                    }
                )

                print("STATUS: ACCESSIBLE")

            except json.JSONDecodeError:

                results.append(
                    {
                        "url": url,
                        "status": "unknown",
                        "availability": "",
                        "video_id": "",
                        "title": "",
                        "duration_sec": None,
                        "error": "Invalid JSON output",
                    }
                )

                print("STATUS: UNKNOWN")

        else:

            error_message = (
                stderr
                if stderr
                else "yt-dlp returned an error"
            )

            results.append(
                {
                    "url": url,
                    "status": "unavailable_or_error",
                    "availability": "",
                    "video_id": "",
                    "title": "",
                    "duration_sec": None,
                    "error": error_message,
                }
            )

            print("STATUS: UNAVAILABLE / ERROR")

    except subprocess.TimeoutExpired:

        results.append(
            {
                "url": url,
                "status": "timeout",
                "availability": "",
                "video_id": "",
                "title": "",
                "duration_sec": None,
                "error": "Timeout after 60 seconds",
            }
        )

        print("STATUS: TIMEOUT")

    except FileNotFoundError:

        print(
            "\nERROR: yt-dlp was not found."
        )

        print(
            "Install it using:"
        )

        print(
            "python -m pip install -U yt-dlp"
        )

        raise SystemExit(1)

    except Exception as error:

        results.append(
            {
                "url": url,
                "status": "error",
                "availability": "",
                "video_id": "",
                "title": "",
                "duration_sec": None,
                "error": str(error),
            }
        )

        print("STATUS: ERROR")


# ============================================================
# SAVE RESULTS
# ============================================================

results_df = pd.DataFrame(results)

results_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("AVAILABILITY SUMMARY")
print("=" * 70)

print(
    results_df["status"]
    .value_counts()
    .to_string()
)

print(
    f"\nTotal URLs checked: "
    f"{len(results_df)}"
)

print(
    f"Accessible: "
    f"{(results_df['status'] == 'accessible').sum()}"
)

print(
    f"Unavailable/errors: "
    f"{(
        results_df['status']
        .isin([
            'unavailable_or_error',
            'error'
        ])
    ).sum()}"
)

print(
    f"Timeouts: "
    f"{(results_df['status'] == 'timeout').sum()}"
)

print(
    f"\nResults saved to:"
)

print(OUTPUT_FILE)

print(
    "\nNo videos were downloaded."
)