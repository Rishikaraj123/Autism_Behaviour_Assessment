from pathlib import Path
import pandas as pd
import re


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# ============================================================
# DATASET PATHS
# ============================================================

ASBD_EXCEL = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "asbd"
    / "asbd.xlsx"
)

SSBD_METADATA = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_annotations.csv"
)

AV_ASD_CSV = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "av-asd"
    / "AV-ASD-main"
    / "AV-ASD-main"
    / "dataset"
    / "csvs"
    / "dataset.csv"
)


# ============================================================
# OUTPUT
# ============================================================

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "overlap"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# HELPER: EXTRACT YOUTUBE ID
# ============================================================

def extract_youtube_id(url):
    """
    Extract the YouTube video ID from a YouTube URL.
    """

    if pd.isna(url):
        return ""

    url = str(url).strip()

    patterns = [
        r"(?:v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            url
        )

        if match:
            return match.group(1)

    return ""


# ============================================================
# 1. LOAD ASBD
# ============================================================

print("=" * 70)
print("DATASET OVERLAP ANALYSIS")
print("=" * 70)

print("\nLoading ASBD...")

if not ASBD_EXCEL.exists():

    raise FileNotFoundError(
        f"ASBD Excel file not found:\n{ASBD_EXCEL}"
    )

asbd_df = pd.read_excel(
    ASBD_EXCEL
)

print(
    f"ASBD rows: {len(asbd_df)}"
)


# ------------------------------------------------------------
# Check ASBD URL column
# ------------------------------------------------------------

if "URL" not in asbd_df.columns:

    raise ValueError(
        "ASBD Excel does not contain a 'URL' column."
    )


asbd_df["youtube_id"] = (
    asbd_df["URL"]
    .apply(extract_youtube_id)
)

asbd_ids = set(
    asbd_df.loc[
        asbd_df["youtube_id"] != "",
        "youtube_id"
    ]
)

print(
    f"Unique ASBD YouTube IDs: {len(asbd_ids)}"
)


# ============================================================
# 2. LOAD SSBD
# ============================================================

print("\nLoading SSBD...")

if not SSBD_METADATA.exists():

    raise FileNotFoundError(
        f"SSBD metadata file not found:\n{SSBD_METADATA}"
    )

ssbd_df = pd.read_csv(
    SSBD_METADATA
)

print(
    f"SSBD rows: {len(ssbd_df)}"
)


# ------------------------------------------------------------
# Display SSBD columns
# ------------------------------------------------------------

print(
    "SSBD columns:"
)

for column in ssbd_df.columns:

    print(
        f"  - {column}"
    )


# ============================================================
# FIND SSBD URL COLUMN
# ============================================================

ssbd_url_column = None

for column in ssbd_df.columns:

    if column.lower() == "url":

        ssbd_url_column = column
        break


if ssbd_url_column is None:

    raise ValueError(
        "Could not find URL column in SSBD metadata."
    )


ssbd_df["youtube_id"] = (
    ssbd_df[ssbd_url_column]
    .apply(extract_youtube_id)
)

ssbd_ids = set(
    ssbd_df.loc[
        ssbd_df["youtube_id"] != "",
        "youtube_id"
    ]
)

print(
    f"Unique SSBD YouTube IDs: {len(ssbd_ids)}"
)


# ============================================================
# 3. LOAD AV-ASD
# ============================================================

print("\nLoading AV-ASD...")

if not AV_ASD_CSV.exists():

    raise FileNotFoundError(
        f"AV-ASD dataset.csv not found:\n{AV_ASD_CSV}"
    )

av_df = pd.read_csv(
    AV_ASD_CSV
)

print(
    f"AV-ASD rows: {len(av_df)}"
)


if "Video_ID" not in av_df.columns:

    raise ValueError(
        "AV-ASD dataset.csv does not contain "
        "'Video_ID' column."
    )


# ============================================================
# EXTRACT ORIGINAL AV-ASD IDs
# ============================================================

av_df["Original_ID"] = (
    av_df["Video_ID"]
    .astype(str)
    .str.rsplit(
        "_",
        n=2
    )
    .str[0]
    .str.strip()
)


# ------------------------------------------------------------
# Keep only IDs that look like YouTube IDs.
#
# AV-ASD also contains Facebook IDs, so we should NOT
# automatically treat every Original_ID as a YouTube ID.
# ------------------------------------------------------------

av_youtube_ids = set()

for video_id in av_df["Original_ID"].unique():

    video_id = str(video_id).strip()

    if re.fullmatch(
        r"[A-Za-z0-9_-]{11}",
        video_id
    ):

        av_youtube_ids.add(video_id)


print(
    f"Unique AV-ASD IDs: "
    f"{len(av_df['Original_ID'].unique())}"
)

print(
    f"AV-ASD IDs matching 11-character YouTube IDs: "
    f"{len(av_youtube_ids)}"
)


# ============================================================
# 4. PAIRWISE OVERLAP
# ============================================================

asbd_ssbd = (
    asbd_ids
    & ssbd_ids
)

asbd_av = (
    asbd_ids
    & av_youtube_ids
)

ssbd_av = (
    ssbd_ids
    & av_youtube_ids
)


# ============================================================
# 5. THREE-WAY OVERLAP
# ============================================================

all_three = (
    asbd_ids
    & ssbd_ids
    & av_youtube_ids
)


# ============================================================
# 6. PRINT SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("OVERLAP SUMMARY")
print("=" * 70)

print(
    f"\nASBD unique videos: "
    f"{len(asbd_ids)}"
)

print(
    f"SSBD unique videos: "
    f"{len(ssbd_ids)}"
)

print(
    f"AV-ASD unique YouTube IDs: "
    f"{len(av_youtube_ids)}"
)


print("\nPAIRWISE OVERLAP")

print(
    f"ASBD ∩ SSBD: "
    f"{len(asbd_ssbd)}"
)

print(
    f"ASBD ∩ AV-ASD: "
    f"{len(asbd_av)}"
)

print(
    f"SSBD ∩ AV-ASD: "
    f"{len(ssbd_av)}"
)

print(
    f"\nASBD ∩ SSBD ∩ AV-ASD: "
    f"{len(all_three)}"
)


# ============================================================
# 7. PRINT OVERLAPPING IDs
# ============================================================

def print_ids(title, ids):

    print(
        f"\n{title} ({len(ids)}):"
    )

    if not ids:

        print("  None")

        return

    for video_id in sorted(ids):

        print(
            f"  {video_id}"
        )


print_ids(
    "ASBD ∩ SSBD",
    asbd_ssbd
)

print_ids(
    "ASBD ∩ AV-ASD",
    asbd_av
)

print_ids(
    "SSBD ∩ AV-ASD",
    ssbd_av
)

print_ids(
    "ASBD ∩ SSBD ∩ AV-ASD",
    all_three
)


# ============================================================
# 8. SAVE OVERLAP REPORT
# ============================================================

records = []

all_ids = (
    asbd_ids
    | ssbd_ids
    | av_youtube_ids
)


for video_id in sorted(all_ids):

    records.append(
        {
            "youtube_id": video_id,
            "ASBD": video_id in asbd_ids,
            "SSBD": video_id in ssbd_ids,
            "AV_ASD": video_id in av_youtube_ids,
        }
    )


overlap_df = pd.DataFrame(
    records
)


OVERLAP_FILE = (
    OUTPUT_DIR
    / "dataset_overlap_report.csv"
)


overlap_df.to_csv(
    OVERLAP_FILE,
    index=False
)


# ============================================================
# 9. SAVE ONLY ACTUAL OVERLAPPING VIDEOS
# ============================================================

pairwise_records = []


for video_id in sorted(
    asbd_ssbd
    | asbd_av
    | ssbd_av
):

    pairwise_records.append(
        {
            "youtube_id": video_id,
            "in_ASBD": video_id in asbd_ids,
            "in_SSBD": video_id in ssbd_ids,
            "in_AV_ASD": video_id in av_youtube_ids,
        }
    )


pairwise_df = pd.DataFrame(
    pairwise_records
)


OVERLAP_ONLY_FILE = (
    OUTPUT_DIR
    / "overlapping_videos_only.csv"
)


pairwise_df.to_csv(
    OVERLAP_ONLY_FILE,
    index=False
)


# ============================================================
# FINAL
# ============================================================

print("\n" + "=" * 70)
print("OVERLAP ANALYSIS COMPLETE")
print("=" * 70)

print(
    "\nFull report:"
)

print(
    OVERLAP_FILE
)

print(
    "\nOverlapping videos only:"
)

print(
    OVERLAP_ONLY_FILE
)

print(
    "\nImportant:"
)

print(
    "This analysis compares source video IDs."
)

print(
    "It does NOT yet compare the actual video content."
)

print(
    "It also does not determine whether two different "
    "source IDs contain visually similar content."
)