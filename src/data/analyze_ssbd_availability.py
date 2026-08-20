from pathlib import Path
import pandas as pd


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ANNOTATION_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_annotations.csv"
)

VIDEO_METADATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_video_metadata.csv"
)

AVAILABILITY_FILE = (
    PROJECT_ROOT
    / "data"
    / "metadata"
    / "ssbd"
    / "ssbd_availability.csv"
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
    / "ssbd_video_availability_analysis.csv"
)


# ============================================================
# LOAD FILES
# ============================================================

annotations = pd.read_csv(ANNOTATION_FILE)

video_metadata = pd.read_csv(VIDEO_METADATA_FILE)

availability = pd.read_csv(AVAILABILITY_FILE)


# ============================================================
# CLEAN URLS
# ============================================================

for dataframe in [
    annotations,
    video_metadata,
    availability
]:
    dataframe["url"] = (
        dataframe["url"]
        .fillna("")
        .astype(str)
        .str.strip()
    )


# ============================================================
# CREATE ONE ROW PER SSBD VIDEO
# ============================================================

# The annotations file has multiple rows for videos
# containing multiple behaviour instances.
#
# We first create a video-level table.

video_level = (
    annotations[
        [
            "video_id",
            "url",
            "duration",
            "frames",
            "persons",
            "conversation"
        ]
    ]
    .drop_duplicates(subset=["video_id"])
    .copy()
)


# ============================================================
# ADD BEHAVIOUR INFORMATION PER VIDEO
# ============================================================

# Categories observed in each video
category_summary = (
    annotations
    .groupby("video_id")["category"]
    .apply(
        lambda values: ", ".join(
            sorted(
                set(
                    str(value).strip()
                    for value in values
                    if pd.notna(value)
                )
            )
        )
    )
    .reset_index(name="behaviour_categories")
)


# Number of behaviour instances in each video
behaviour_count = (
    annotations
    .groupby("video_id")
    .size()
    .reset_index(name="behaviour_instance_count")
)


# Intensity information per video
intensity_summary = (
    annotations
    .groupby("video_id")["intensity"]
    .apply(
        lambda values: ", ".join(
            sorted(
                set(
                    str(value).strip()
                    for value in values
                    if pd.notna(value)
                )
            )
        )
    )
    .reset_index(name="intensities")
)


# ============================================================
# MERGE VIDEO-LEVEL INFORMATION
# ============================================================

video_level = video_level.merge(
    category_summary,
    on="video_id",
    how="left"
)

video_level = video_level.merge(
    behaviour_count,
    on="video_id",
    how="left"
)

video_level = video_level.merge(
    intensity_summary,
    on="video_id",
    how="left"
)


# ============================================================
# ADD YOUTUBE AVAILABILITY
# ============================================================

availability_columns = [
    "url",
    "status",
    "availability",
    "video_id",
    "title",
    "duration_sec",
    "error"
]

availability_small = availability[
    availability_columns
].copy()


# Rename yt-dlp video ID so it is not confused
# with the SSBD annotation video ID.

availability_small = availability_small.rename(
    columns={
        "video_id": "youtube_video_id"
    }
)


video_level = video_level.merge(
    availability_small,
    on="url",
    how="left"
)


# ============================================================
# ACCESSIBILITY FLAG
# ============================================================

video_level["accessible"] = (
    video_level["status"] == "accessible"
)


# ============================================================
# SAVE FULL VIDEO-LEVEL REPORT
# ============================================================

video_level.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("=" * 70)
print("SSBD VIDEO-LEVEL AVAILABILITY ANALYSIS")
print("=" * 70)

print(
    f"\nTotal SSBD annotation/video records: "
    f"{len(video_level)}"
)

print(
    f"Accessible SSBD videos: "
    f"{video_level['accessible'].sum()}"
)

print(
    f"Unavailable/error SSBD videos: "
    f"{(~video_level['accessible']).sum()}"
)


# ============================================================
# CATEGORY × ACCESSIBILITY
# ============================================================

print("\n" + "=" * 70)
print("VIDEO CATEGORY × AVAILABILITY")
print("=" * 70)

for category in [
    "armflapping",
    "headbanging",
    "spinning"
]:

    category_videos = video_level[
        video_level["behaviour_categories"]
        .fillna("")
        .str.contains(
            category,
            case=False,
            regex=False
        )
    ]

    accessible_count = (
        category_videos["accessible"]
        .sum()
    )

    total_count = len(category_videos)

    print(
        f"{category}: "
        f"{accessible_count}/{total_count} accessible"
    )


# ============================================================
# ACCESSIBLE BEHAVIOUR INSTANCES
# ============================================================

print("\n" + "=" * 70)
print("BEHAVIOUR INSTANCES IN ACCESSIBLE VIDEOS")
print("=" * 70)

accessible_video_ids = set(
    video_level.loc[
        video_level["accessible"],
        "video_id"
    ]
)

accessible_annotations = annotations[
    annotations["video_id"].isin(
        accessible_video_ids
    )
]

print(
    f"Behaviour instances in accessible videos: "
    f"{len(accessible_annotations)}"
)

print("\nCategory distribution:")

print(
    accessible_annotations["category"]
    .value_counts()
    .to_string()
)


# ============================================================
# INTENSITY IN ACCESSIBLE VIDEOS
# ============================================================

print("\n" + "=" * 70)
print("INTENSITY IN ACCESSIBLE VIDEOS")
print("=" * 70)

print(
    accessible_annotations["intensity"]
    .value_counts()
    .to_string()
)


# ============================================================
# PERSON COUNT
# ============================================================

print("\n" + "=" * 70)
print("PERSON COUNT IN ACCESSIBLE VIDEOS")
print("=" * 70)

print(
    video_level.loc[
        video_level["accessible"],
        "persons"
    ]
    .value_counts()
    .sort_index()
    .to_string()
)


# ============================================================
# CONVERSATION
# ============================================================

print("\n" + "=" * 70)
print("CONVERSATION IN ACCESSIBLE VIDEOS")
print("=" * 70)

print(
    video_level.loc[
        video_level["accessible"],
        "conversation"
    ]
    .value_counts()
    .to_string()
)


# ============================================================
# MULTI-CATEGORY VIDEOS
# ============================================================

print("\n" + "=" * 70)
print("MULTI-CATEGORY VIDEOS")
print("=" * 70)

multi_category = video_level[
    video_level["behaviour_categories"]
    .fillna("")
    .str.contains(",")
]

print(
    f"Total multi-category videos: "
    f"{len(multi_category)}"
)

print(
    f"Accessible multi-category videos: "
    f"{multi_category['accessible'].sum()}"
)

if not multi_category.empty:

    print(
        "\nDetails:"
    )

    print(
        multi_category[
            [
                "video_id",
                "url",
                "behaviour_categories",
                "accessible"
            ]
        ].to_string(index=False)
    )


# ============================================================
# DUPLICATE SOURCE URL
# ============================================================

print("\n" + "=" * 70)
print("DUPLICATE SOURCE URL CHECK")
print("=" * 70)

duplicate_sources = (
    video_level
    .groupby("url")["video_id"]
    .apply(list)
)

duplicate_sources = duplicate_sources[
    duplicate_sources.apply(len) > 1
]

print(
    f"Duplicate source URLs: "
    f"{len(duplicate_sources)}"
)

if not duplicate_sources.empty:

    print(
        duplicate_sources.to_string()
    )


# ============================================================
# FINAL FILE
# ============================================================

print("\n" + "=" * 70)
print("ANALYSIS COMPLETE")
print("=" * 70)

print(
    "\nReport saved to:"
)

print(OUTPUT_FILE)

print(
    "\nNo videos were downloaded."
)
print(
    "No preprocessing was performed."
)
print(
    "No model training was performed."
)