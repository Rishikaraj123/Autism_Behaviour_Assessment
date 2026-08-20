from pathlib import Path
import pandas as pd
PROJECT_ROOT = Path(__file__).resolve().parents[2]

AV_ASD_ROOT = (PROJECT_ROOT
    / "data"
    / "raw"
    / "av-asd"
    / "AV-ASD-main"
    / "AV-ASD-main"
)
CSV_FILE = (
    AV_ASD_ROOT
    / "dataset"
    / "csvs"
    / "dataset.csv"
)

VIDEO_CLIP_DIR = (
    AV_ASD_ROOT
    / "dataset"
    / "clips_video"
)

AUDIO_CLIP_DIR = (
    AV_ASD_ROOT
    / "dataset"
    / "clips_audio"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "av_asd"
)
OUTPUT_FILE = (
    OUTPUT_DIR
    / "av_asd_manifest.csv"
)
OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)
if not CSV_FILE.exists():
    raise FileNotFoundError(
        f"Dataset CSV not found:\n{CSV_FILE}"
    )

if not VIDEO_CLIP_DIR.exists():
    raise FileNotFoundError(
        f"Video clip directory not found:\n{VIDEO_CLIP_DIR}"
    )

if not AUDIO_CLIP_DIR.exists():
    raise FileNotFoundError(
        f"Audio clip directory not found:\n{AUDIO_CLIP_DIR}"
    )
print("=" * 70)
print("AV-ASD MANIFEST CREATION")
print("=" * 70)

print("\nLoading dataset.csv...")

df = pd.read_csv(CSV_FILE)

print(
    f"Dataset rows: {len(df)}"
)
if "Video_ID" not in df.columns:
    raise ValueError(
        "dataset.csv does not contain Video_ID."
    )
df["Video_ID"] = (
    df["Video_ID"]
    .astype(str)
    .str.strip()
)
records = []

video_files = sorted(
    VIDEO_CLIP_DIR.glob("*.mp4")
)

print(
    f"Video clips found: {len(video_files)}"
)

for video_file in video_files:

    clip_name = video_file.stem

    # --------------------------------------------------------
    # Video_ID format:
    #
    # original_video_id_start_end
    # --------------------------------------------------------

    parts = clip_name.rsplit("_", 2)

    if len(parts) != 3:

        print(
            f"Skipping invalid filename: {clip_name}"
        )

        continue


    original_id = parts[0]

    start_time = int(parts[1])

    end_time = int(parts[2])

    dataset_video_id = (
        f"_{original_id}_{start_time}_{end_time}"
    )


    # --------------------------------------------------------
    # Some IDs in the CSV have leading spaces.
    # Search using stripped values.
    # --------------------------------------------------------

    matching_rows = df[
        df["Video_ID"].str.strip()
        == dataset_video_id
    ]
    # --------------------------------------------------------
    # If direct match fails, try without the leading "_"
    # --------------------------------------------------------

    if matching_rows.empty:

        matching_rows = df[
            df["Video_ID"].str.strip()
            == f"{original_id}_{start_time}_{end_time}"
        ]


    if matching_rows.empty:

        print(
            f"No metadata found for: {clip_name}"
        )

        continue


    row = matching_rows.iloc[0]
     # --------------------------------------------------------
    # AUDIO FILE
    # --------------------------------------------------------

    audio_file = (
        AUDIO_CLIP_DIR
        / f"{clip_name}.wav"
    )


    # --------------------------------------------------------
    # RECORD
    # --------------------------------------------------------

    record = {

        "clip_id":
            clip_name,

        "original_video_id":
            original_id,

        "start_time":
            start_time,
           "end_time":
            end_time,

        "duration":
            end_time - start_time,

        "video_path":
            str(video_file),

        "audio_path":
            str(audio_file),

        "audio_exists":
            audio_file.exists(),
    }


    # --------------------------------------------------------
    # ADD ALL DATASET LABELS
    # --------------------------------------------------------

    for column in df.columns:

        if column != "Video_ID":

            record[column] = row[column]


    records.append(record)


# ============================================================
# CREATE DATAFRAME
# ============================================================

manifest = pd.DataFrame(records)


# ============================================================
# SAVE
# ============================================================

manifest.to_csv(
    OUTPUT_FILE,
    index=False
)
print("\n" + "=" * 70)
print("MANIFEST CREATION COMPLETE")
print("=" * 70)

print(
    f"\nManifest rows: {len(manifest)}"
)

print(
    f"Video clips found: {len(video_files)}"
)

print(
    f"Audio clips missing: "
    f"{(~manifest['audio_exists']).sum()}"
)

print(
    "\nSaved manifest:"
)

print(
    OUTPUT_FILE
)