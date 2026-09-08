"""
prepare_dataset.py

Builds a manageable, capped subset of the "140k Real and Fake Faces" dataset
for training, without duplicating or shuffling across the original
train/valid/test boundaries the dataset ships with (avoids train/test leakage).

Download the dataset first (one of):
  - Kaggle website: https://www.kaggle.com/datasets/xhlulu/140k-real-and-fake-faces
  - Kaggle CLI:
        pip install kaggle
        kaggle datasets download -d xhlulu/140k-real-and-fake-faces
        unzip 140k-real-and-fake-faces.zip -d /path/to/raw_dataset

The downloaded dataset already ships with this structure (folder names can
vary slightly by mirror — pass --real-name / --fake-name if yours differ):

    raw_dataset/
        train/
            real/*.jpg
            fake/*.jpg
        valid/
            real/*.jpg
            fake/*.jpg
        test/
            real/*.jpg
            fake/*.jpg

Usage:
    python prepare_dataset.py --source /path/to/raw_dataset

This copies a capped, randomly-sampled subset (sizes from config.py) into
training/data/{train,val,test}/{real,fake}/, which is what dataset.py reads.
"""

import argparse
import random
import shutil
from pathlib import Path

import config

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def _list_images(folder: Path):
    if not folder.exists():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)


def _copy_subset(source_folder: Path, dest_folder: Path, limit: int, rng: random.Random):
    images = _list_images(source_folder)
    if not images:
        raise FileNotFoundError(
            f"No images found in {source_folder}. Check --source and the folder names "
            f"(use --real-name/--fake-name/--valid-name if your download uses different names)."
        )

    rng.shuffle(images)
    selected = images[:limit]

    if len(selected) < limit:
        print(
            f"  Warning: only {len(selected)} images available in {source_folder} "
            f"(requested {limit}). Using all available images."
        )

    dest_folder.mkdir(parents=True, exist_ok=True)
    for src in selected:
        shutil.copy2(src, dest_folder / src.name)

    print(f"  Copied {len(selected)} images: {source_folder} -> {dest_folder}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", required=True, help="Path to the downloaded/extracted raw dataset root")
    parser.add_argument("--train-name", default="train", help="Name of the training split folder (default: train)")
    parser.add_argument("--valid-name", default="valid", help="Name of the validation split folder (default: valid)")
    parser.add_argument("--test-name", default="test", help="Name of the test split folder (default: test)")
    parser.add_argument("--real-name", default="real", help="Name of the real-class subfolder (default: real)")
    parser.add_argument("--fake-name", default="fake", help="Name of the fake-class subfolder (default: fake)")
    args = parser.parse_args()

    source_root = Path(args.source).expanduser().resolve()
    rng = random.Random(config.RANDOM_SEED)

    splits = [
        (args.train_name, config.TRAIN_DIR, config.IMAGES_PER_CLASS_TRAIN),
        (args.valid_name, config.VAL_DIR, config.IMAGES_PER_CLASS_VAL),
        (args.test_name, config.TEST_DIR, config.IMAGES_PER_CLASS_TEST),
    ]

    for split_name, dest_split_dir, limit in splits:
        print(f"\n[{split_name}] target: {limit} images per class")
        for class_name, source_class_name in (("real", args.real_name), ("fake", args.fake_name)):
            source_folder = source_root / split_name / source_class_name
            dest_folder = dest_split_dir / class_name
            _copy_subset(source_folder, dest_folder, limit, rng)

    print(
        f"\nDone. Dataset subset ready under {config.DATA_DIR}\n"
        f"Total images: "
        f"{2 * (config.IMAGES_PER_CLASS_TRAIN + config.IMAGES_PER_CLASS_VAL + config.IMAGES_PER_CLASS_TEST)} "
        f"(capped; adjust IMAGES_PER_CLASS_* in config.py to use more/less)."
    )


if __name__ == "__main__":
    main()
