import csv
import os

csv_path = r"c:\Users\Joni Jessica\OneDrive\Desktop\AG\data\outfits.csv"
img_dir = r"c:\Users\Joni Jessica\OneDrive\Desktop\AG\static\images"

with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    # Get the raw value from the column
    csv_raw_paths = [row["image_path"] for row in reader]

# Extract the filename, and let's check for leading/trailing spaces
csv_images = []
for p in csv_raw_paths:
    filename = p.replace("static/images/", "")
    csv_images.append((filename, filename.strip() != filename))

actual_images = os.listdir(img_dir)

csv_filenames = [c[0].strip() for c in csv_images]

missing_in_dir = []
for f in csv_filenames:
    if f not in actual_images:
        missing_in_dir.append(f)

extra_in_dir = []
for f in actual_images:
    if f not in csv_filenames:
        extra_in_dir.append(f)

print("=== Missing from static/images (Present in CSV but file not found on disk) ===")
for m in sorted(set(missing_in_dir)):
    print(f"- {m}")

print("\n=== Extra in static/images (File exists on disk but not used in CSV) ===")
for e in sorted(set(extra_in_dir)):
    print(f"- {e}")

print("\n=== CSV entries with leading/trailing spaces in filename ===")
for raw, has_space in csv_images:
    if has_space:
        print(f"- '{raw}'")

print("\n=== Actual files in static/images with spaces or weird characters ===")
for a in actual_images:
    if " " in a:
        print(f"- '{a}'")

