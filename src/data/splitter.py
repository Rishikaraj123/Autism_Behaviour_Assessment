"""
global_splitter.py

WHY THIS EXISTS (supersedes the earlier per-dataset splitter.py):
  overlap_check.py / your own dataset_overlap.py proved that ASBD, SSBD, and
  AV-ASD are NOT independent collections of videos - they share actual
  source videos (SSBD is a strict subset of ASBD by YouTube ID; AV-ASD
  overlaps ~67% with ASBD and ~64% with SSBD).

  That means splitting each dataset separately (train/val/test computed
  independently for ASBD, then again for SSBD, then again for AV-ASD) can
  put the SAME underlying video into train via one dataset folder and into
  test via another. That's leakage just as serious as a bad within-dataset
  split, and it's easy to miss because it happens ACROSS folders.

  This script fixes that by building ONE global identity space (YouTube ID),
  assigning every unique video to exactly one split, and then deriving each
  dataset's train/val/test file lists FROM that single global assignment.

HOW IDS ARE EXTRACTED PER DATASET:
  - ASBD, SSBD: raw video filenames already ARE the YouTube ID
    (e.g. data/raw/asbd/videos/_86EbprAhR0.mp4 -> "_86EbprAhR0").
  - AV-ASD: filenames may carry a dataset-specific suffix (your own
    dataset_overlap.py handles this by rsplitting on "_" twice to recover
    the "Original_ID"). This script applies the same rule, and FALLS BACK
    to the raw stem, printing what it did, so you can sanity-check it
    against a few filenames before trusting it.

USAGE:
  python global_splitter.py \
      --asbd-dir data/raw/asbd/videos \
      --ssbd-dir data/raw/ssbd/ssbd-release/videos \
      --avasd-dir data/raw/av-asd/AV-ASD-main/AV-ASD-main/dataset/original_videos \
      --out-dir data/splits --train 0.7 --val 0.15 --test 0.15 --seed 42
"""

import argparse
import json
import random
import re
from pathlib import Path


def asbd_ssbd_id(stem: str) -> tuple[str, str]:
    # Filenames already are the YouTube ID for these two datasets.
    return stem, "youtube"


def avasd_id(stem: str) -> tuple[str, str]:
    """
    AV-ASD filenames come in three shapes we've actually observed:
      1. Clean 11-char YouTube ID, e.g. "02mvgUiO-eU" - use as-is.
      2. Facebook-style numeric ID, e.g. "1058358794819229" - use as-is
         (long digit string; can never collide with an 11-char YouTube ID).
      3. yt-dlp format-code artifact, e.g. "fje8s6TRKiI.f399" - the ".f399"
         is a download-tool tag, not part of the ID. Strip it.
      4. <YOUTUBE_ID>_<segment>_<clip> suffix pattern (seen in some AV-ASD
         variants) - strip the last two "_"-separated parts.

    Returns (id, status) where status is "youtube", "facebook",
    "stripped-artifact", or "unrecognized" (needs manual check).
    """
    # Case 3: strip a trailing yt-dlp format-code artifact like ".f399"
    cleaned = re.sub(r"\.f\d+$", "", stem)
    if cleaned != stem:
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", cleaned):
            return cleaned, "stripped-artifact"

    # Case 1: already a clean 11-char YouTube ID
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", stem):
        return stem, "youtube"

    # Case 2: Facebook-style long numeric ID
    if re.fullmatch(r"\d{10,}", stem):
        return stem, "facebook"

    # Case 4: <id>_<segment>_<clip> suffix pattern
    parts = stem.rsplit("_", 2)
    candidate = parts[0]
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        return candidate, "youtube"

    # Nothing recognized - use the raw stem but flag it for manual review.
    return stem, "unrecognized"


def collect(dataset_name: str, root: Path, id_fn) -> dict[str, str]:
    """Returns {youtube_id: original_filename} for one dataset folder."""
    if not root.exists():
        print(f"  WARNING: {dataset_name} path does not exist: {root.resolve()} (skipping)")
        return {}
    mapping = {}
    status_counts: dict[str, int] = {}
    unrecognized = []
    for mp4 in root.rglob("*.mp4"):
        vid, status = id_fn(mp4.stem)
        status_counts[status] = status_counts.get(status, 0) + 1
        if status == "unrecognized":
            unrecognized.append(mp4.name)
        mapping[vid] = mp4.name
    print(f"  {dataset_name:8s}: {len(mapping)} videos found under {root}  "
          f"({', '.join(f'{k}={v}' for k, v in status_counts.items())})")
    if unrecognized:
        print(f"    UNRECOGNIZED ID FORMAT ({len(unrecognized)}) - verify these manually:")
        for name in unrecognized[:10]:
            print(f"      {name}")
        if len(unrecognized) > 10:
            print(f"      ... and {len(unrecognized) - 10} more")
    return mapping


def main():
    p = argparse.ArgumentParser(description="Global leakage-safe split across ASBD/SSBD/AV-ASD")
    p.add_argument("--asbd-dir", type=str, default="data/raw/asbd/videos")
    p.add_argument("--ssbd-dir", type=str, default="data/raw/ssbd/videos")
    p.add_argument("--avasd-dir", type=str, default="data/raw/av-asd/AV-ASD-main/AV-ASD-main/dataset/original_videos")
    p.add_argument("--out-dir", type=str, default="data/splits")
    p.add_argument("--avasd-log-out", type=str, default="data/metadata/av-asd/av_asd_download_log.csv",
                    help="AV-ASD has no saved download log (per user), so this script "
                         "reconstructs one from the actual downloaded files and writes it here.")
    p.add_argument("--train", type=float, default=0.7)
    p.add_argument("--val", type=float, default=0.15)
    p.add_argument("--test", type=float, default=0.15)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    print("Scanning datasets...")
    per_dataset = {
        "asbd": collect("asbd", Path(args.asbd_dir), asbd_ssbd_id),
        "ssbd": collect("ssbd", Path(args.ssbd_dir), asbd_ssbd_id),
        "av-asd": collect("av-asd", Path(args.avasd_dir), avasd_id),
    }

    # AV-ASD has no saved download log (confirmed by user), unlike ASBD/SSBD
    # which each have one under data/metadata/<dataset>/<dataset>_download_log.csv.
    # Reconstruct an equivalent log purely from what's on disk right now, so
    # your metadata/ folder has matching records for all three datasets -
    # useful for the report appendix and for anyone re-running this later.
    if per_dataset["av-asd"]:
        avasd_log_path = Path(args.avasd_log_out)
        avasd_log_path.parent.mkdir(parents=True, exist_ok=True)
        import csv as _csv
        with open(avasd_log_path, "w", newline="") as f:
            writer = _csv.writer(f)
            writer.writerow(["filename", "derived_youtube_id"])
            for vid, fname in sorted(per_dataset["av-asd"].items()):
                writer.writerow([fname, vid])
        print(f"  Reconstructed AV-ASD download log ({len(per_dataset['av-asd'])} rows) -> {avasd_log_path}")

    # Build global id -> set of datasets that contain it, and id -> {dataset: filename}
    global_ids: dict[str, dict[str, str]] = {}
    for ds_name, mapping in per_dataset.items():
        for vid, fname in mapping.items():
            global_ids.setdefault(vid, {})[ds_name] = fname

    total_unique = len(global_ids)
    shared = {vid: ds for vid, ds in global_ids.items() if len(ds) > 1}
    print(f"\nTotal unique videos across the 3 downloaded folders: {total_unique}")
    print(f"Videos appearing in more than one dataset folder: {len(shared)}")
    if shared:
        example = list(shared.items())[:5]
        print("Examples:", {k: list(v.keys()) for k, v in example})

    # Split at the GLOBAL video-id level - every id goes to exactly one split,
    # so no id can appear in two different splits no matter which dataset
    # folder(s) it came from.
    ids = sorted(global_ids.keys())
    rng = random.Random(args.seed)
    rng.shuffle(ids)
    n = len(ids)
    n_train = round(n * args.train)
    n_val = round(n * args.val)
    split_of = {}
    for vid in ids[:n_train]:
        split_of[vid] = "train"
    for vid in ids[n_train:n_train + n_val]:
        split_of[vid] = "val"
    for vid in ids[n_train + n_val:]:
        split_of[vid] = "test"

    # Derive per-dataset split files from the global assignment.
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for ds_name, mapping in per_dataset.items():
        ds_split = {"train": [], "val": [], "test": []}
        for vid in mapping:
            ds_split[split_of[vid]].append(vid)
        for k in ds_split:
            ds_split[k] = sorted(ds_split[k])
        out_path = out_dir / f"{ds_name}_split.json"
        with open(out_path, "w") as f:
            json.dump({
                "split_mode": "global-id, leakage-safe across datasets",
                "seed": args.seed,
                "ratios": {"train": args.train, "val": args.val, "test": args.test},
                **ds_split,
            }, f, indent=2)
        summary[ds_name] = {k: len(v) for k, v in ds_split.items()}
        print(f"{ds_name}: train={len(ds_split['train'])} val={len(ds_split['val'])} "
              f"test={len(ds_split['test'])} -> {out_path}")

    # Global manifest for reference / debugging.
    manifest_path = out_dir / "global_split_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump({
            "total_unique_videos": total_unique,
            "cross_dataset_duplicates": len(shared),
            "split_of": split_of,
        }, f, indent=2)
    print(f"\nGlobal manifest written to {manifest_path}")
    print("\nGuarantee: no YouTube video ID appears in more than one split, "
          "even though it may physically exist as a file in more than one "
          "dataset folder.")


if __name__ == "__main__":
    main()