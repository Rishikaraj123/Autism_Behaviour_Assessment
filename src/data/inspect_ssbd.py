from pathlib import Path
import re
import xml.etree.ElementTree as ET
import pandas as pd
from pypdf import PdfReader


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SSBD_ROOT = PROJECT_ROOT / "data" / "raw" / "ssbd" / "ssbd-release"
ANNOTATIONS_DIR = SSBD_ROOT / "Annotations"
URL_PDF = SSBD_ROOT / "url-list.pdf"

OUTPUT_DIR = PROJECT_ROOT / "data" / "metadata" / "ssbd"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clean_text(value):
    if value is None:
        return ""
    return value.strip()


def parse_time_range(time_text):
    """
    SSBD format:
        start:end

    Example:
        18:24

    According to the SSBD README, values are seconds.
    """

    if not time_text:
        return None, None

    parts = time_text.strip().split(":")

    if len(parts) != 2:
        return None, None

    try:
        start = float(parts[0])
        end = float(parts[1])
        return start, end
    except ValueError:
        return None, None


# ============================================================
# STEP 1 — CHECK DIRECTORY STRUCTURE
# ============================================================

print("=" * 70)
print("SSBD DATASET INSPECTION")
print("=" * 70)

print("\nProject root:")
print(PROJECT_ROOT)

print("\nSSBD root:")
print(SSBD_ROOT)

if not SSBD_ROOT.exists():
    print("\nERROR: SSBD root folder does not exist.")
    print("Expected:")
    print(SSBD_ROOT)
    raise SystemExit

if not ANNOTATIONS_DIR.exists():
    print("\nERROR: Annotations folder was not found.")
    raise SystemExit

if not URL_PDF.exists():
    print("\nERROR: url-list.pdf was not found.")
    raise SystemExit

print("\nRequired SSBD files/folders found.")


# ============================================================
# STEP 2 — FIND ANNOTATION FILES
# ============================================================

print("\n" + "=" * 70)
print("ANNOTATION FILES")
print("=" * 70)

annotation_files = sorted(
    [
        file
        for file in ANNOTATIONS_DIR.iterdir()
        if file.is_file()
    ]
)

print(f"\nTotal annotation files found: {len(annotation_files)}")

if len(annotation_files) != 75:
    print(
        "WARNING: Expected approximately 75 annotation files "
        "according to the original SSBD release."
    )


# ============================================================
# STEP 3 — PARSE XML ANNOTATIONS
# ============================================================

print("\n" + "=" * 70)
print("PARSING ANNOTATIONS")
print("=" * 70)

annotation_records = []

failed_files = []

for annotation_file in annotation_files:

    try:

        tree = ET.parse(annotation_file)
        root = tree.getroot()

        video_id = clean_text(root.attrib.get("id"))
        keyword = clean_text(root.attrib.get("keyword"))

        url_element = root.find("url")
        url = clean_text(
            url_element.text if url_element is not None else ""
        )

        height_element = root.find("height")
        width_element = root.find("width")
        frames_element = root.find("frames")
        persons_element = root.find("persons")
        duration_element = root.find("duration")
        conversation_element = root.find("conversation")

        height = clean_text(
            height_element.text if height_element is not None else ""
        )

        width = clean_text(
            width_element.text if width_element is not None else ""
        )

        frames = clean_text(
            frames_element.text if frames_element is not None else ""
        )

        persons = clean_text(
            persons_element.text if persons_element is not None else ""
        )

        duration = clean_text(
            duration_element.text if duration_element is not None else ""
        )

        conversation = clean_text(
            conversation_element.text
            if conversation_element is not None
            else ""
        )

        behaviours_element = root.find("behaviours")

        if behaviours_element is None:

            annotation_records.append(
                {
                    "annotation_file": annotation_file.name,
                    "video_id": video_id,
                    "keyword": keyword,
                    "url": url,
                    "height": height,
                    "width": width,
                    "frames": frames,
                    "persons": persons,
                    "duration": duration,
                    "conversation": conversation,
                    "behaviour_id": "",
                    "start_time_sec": None,
                    "end_time_sec": None,
                    "bodypart": "",
                    "category": "",
                    "intensity": "",
                    "modality": "",
                }
            )

            continue

        behaviour_elements = behaviours_element.findall("behaviour")

        for behaviour in behaviour_elements:

            behaviour_id = clean_text(
                behaviour.attrib.get("id")
            )

            time_element = behaviour.find("time")
            bodypart_element = behaviour.find("bodypart")
            category_element = behaviour.find("category")
            intensity_element = behaviour.find("intensity")
            modality_element = behaviour.find("modality")

            time_text = clean_text(
                time_element.text
                if time_element is not None
                else ""
            )

            start_time, end_time = parse_time_range(time_text)

            bodypart = clean_text(
                bodypart_element.text
                if bodypart_element is not None
                else ""
            )

            category = clean_text(
                category_element.text
                if category_element is not None
                else ""
            )

            intensity = clean_text(
                intensity_element.text
                if intensity_element is not None
                else ""
            )

            modality = clean_text(
                modality_element.text
                if modality_element is not None
                else ""
            )

            annotation_records.append(
                {
                    "annotation_file": annotation_file.name,
                    "video_id": video_id,
                    "keyword": keyword,
                    "url": url,
                    "height": height,
                    "width": width,
                    "frames": frames,
                    "persons": persons,
                    "duration": duration,
                    "conversation": conversation,
                    "behaviour_id": behaviour_id,
                    "start_time_sec": start_time,
                    "end_time_sec": end_time,
                    "bodypart": bodypart,
                    "category": category,
                    "intensity": intensity,
                    "modality": modality,
                }
            )

    except Exception as error:

        failed_files.append(
            {
                "file": annotation_file.name,
                "error": str(error),
            }
        )


annotation_df = pd.DataFrame(annotation_records)

print(
    f"\nTotal behaviour annotation records: "
    f"{len(annotation_df)}"
)

print(
    f"Unique videos represented: "
    f"{annotation_df['video_id'].nunique()}"
)

print(
    f"Failed annotation files: "
    f"{len(failed_files)}"
)


# ============================================================
# STEP 4 — BEHAVIOUR DISTRIBUTION
# ============================================================

print("\n" + "=" * 70)
print("BEHAVIOUR DISTRIBUTION")
print("=" * 70)

if not annotation_df.empty:

    print(
        annotation_df["category"]
        .value_counts(dropna=False)
        .to_string()
    )


# ============================================================
# STEP 5 — INTENSITY DISTRIBUTION
# ============================================================

print("\n" + "=" * 70)
print("INTENSITY DISTRIBUTION")
print("=" * 70)

if not annotation_df.empty:

    print(
        annotation_df["intensity"]
        .value_counts(dropna=False)
        .to_string()
    )


# ============================================================
# STEP 6 — BODY PART DISTRIBUTION
# ============================================================

print("\n" + "=" * 70)
print("BODY PART DISTRIBUTION")
print("=" * 70)

if not annotation_df.empty:

    print(
        annotation_df["bodypart"]
        .value_counts(dropna=False)
        .to_string()
    )


# ============================================================
# STEP 7 — PERSON COUNT
# ============================================================

print("\n" + "=" * 70)
print("NUMBER OF PERSONS PER VIDEO")
print("=" * 70)

video_df = (
    annotation_df[
        [
            "video_id",
            "persons",
            "duration",
            "frames",
            "conversation",
            "url",
        ]
    ]
    .drop_duplicates(subset=["video_id"])
)

print(
    video_df["persons"]
    .value_counts(dropna=False)
    .sort_index()
    .to_string()
)


# ============================================================
# STEP 8 — CONVERSATION DISTRIBUTION
# ============================================================

print("\n" + "=" * 70)
print("CONVERSATION DISTRIBUTION")
print("=" * 70)

print(
    video_df["conversation"]
    .value_counts(dropna=False)
    .to_string()
)


# ============================================================
# STEP 9 — MULTIPLE BEHAVIOUR CATEGORIES PER VIDEO
# ============================================================

print("\n" + "=" * 70)
print("MULTIPLE BEHAVIOUR CATEGORIES")
print("=" * 70)

behaviour_counts = (
    annotation_df
    .groupby("video_id")["category"]
    .nunique()
)

print(
    f"Videos containing more than one behaviour category: "
    f"{(behaviour_counts > 1).sum()}"
)

print(
    f"Videos containing exactly one behaviour category: "
    f"{(behaviour_counts == 1).sum()}"
)


# ============================================================
# STEP 10 — READ URL LIST PDF
# ============================================================

print("\n" + "=" * 70)
print("URL LIST PDF")
print("=" * 70)

pdf_text = ""

try:

    reader = PdfReader(str(URL_PDF))

    print(f"\nPDF pages: {len(reader.pages)}")

    for page in reader.pages:

        text = page.extract_text()

        if text:
            pdf_text += text + "\n"

except Exception as error:

    print("Could not read URL PDF:")
    print(error)


# ============================================================
# STEP 11 — EXTRACT YOUTUBE URLS
# ============================================================

youtube_urls = re.findall(
    r"https?://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[^\s]+",
    pdf_text
)

youtube_urls = [
    url.rstrip(".,);")
    for url in youtube_urls
]

youtube_urls = list(dict.fromkeys(youtube_urls))

print(
    f"\nUnique YouTube URLs detected in PDF: "
    f"{len(youtube_urls)}"
)

for url in youtube_urls[:5]:
    print(url)

# ============================================================
# STEP 11A — COMPARE ANNOTATION URLS WITH PDF URLS
# ============================================================

print("\n" + "=" * 70)
print("URL CONSISTENCY CHECK")
print("=" * 70)

annotation_video_urls = (
    annotation_df[
        ["video_id", "url"]
    ]
    .drop_duplicates(subset=["video_id"])
)

annotation_video_urls["url"] = (
    annotation_video_urls["url"]
    .fillna("")
    .astype(str)
    .str.strip()
)

pdf_url_set = set(youtube_urls)

annotation_url_set = set(
    annotation_video_urls.loc[
        annotation_video_urls["url"] != "",
        "url"
    ]
)

missing_from_pdf = annotation_video_urls[
    annotation_video_urls["url"].isin(
        annotation_url_set - pdf_url_set
    )
]

print(
    f"Unique URLs in annotation XML files: "
    f"{len(annotation_url_set)}"
)

print(
    f"Unique URLs extracted from PDF: "
    f"{len(pdf_url_set)}"
)

print(
    f"Annotation URLs missing from PDF: "
    f"{len(missing_from_pdf)}"
)

if not missing_from_pdf.empty:
    print("\nVideos whose annotation URL is missing from the PDF:")
    print(
        missing_from_pdf[
            ["video_id", "url"]
        ].to_string(index=False)
    )

duplicate_annotation_urls = (
    annotation_video_urls[
        annotation_video_urls["url"] != ""
    ]
    .groupby("url")["video_id"]
    .apply(list)
)

duplicate_annotation_urls = duplicate_annotation_urls[
    duplicate_annotation_urls.apply(len) > 1
]

print(
    f"\nURLs shared by multiple annotation videos: "
    f"{len(duplicate_annotation_urls)}"
)

if not duplicate_annotation_urls.empty:
    print(
        duplicate_annotation_urls.to_string()
    )
# ============================================================
# STEP 12 — SAVE METADATA
# ============================================================

annotation_output = OUTPUT_DIR / "ssbd_annotations.csv"

annotation_df.to_csv(
    annotation_output,
    index=False
)

video_output = OUTPUT_DIR / "ssbd_video_metadata.csv"

video_df.to_csv(
    video_output,
    index=False
)

url_output = OUTPUT_DIR / "ssbd_urls_from_pdf.txt"

with open(
    url_output,
    "w",
    encoding="utf-8"
) as file:

    for url in youtube_urls:
        file.write(url + "\n")


# ============================================================
# STEP 13 — SAVE FAILED FILE REPORT
# ============================================================

if failed_files:

    failed_df = pd.DataFrame(failed_files)

    failed_output = OUTPUT_DIR / "failed_annotations.csv"

    failed_df.to_csv(
        failed_output,
        index=False
    )


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("INSPECTION COMPLETE")
print("=" * 70)

print(
    f"\nAnnotation records: {len(annotation_df)}"
)

print(
    f"Unique videos: {annotation_df['video_id'].nunique()}"
)

print(
    f"YouTube URLs extracted: {len(youtube_urls)}"
)

print("\nGenerated files:")

print(annotation_output)
print(video_output)
print(url_output)

if failed_files:
    print(failed_output)

print("\nNo videos were downloaded.")
print("No preprocessing was performed.")
print("No model training was performed.")

