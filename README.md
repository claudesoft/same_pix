# Same Pix - Fast Image Similarity Finder & Deduplicator

This Python script is designed to rapidly find similar images across different formats (such as HEIC, JPG, PNG) within a directory. It uses perceptual hashing (pHash) to detect visual similarities. 

**New Feature:** It now intelligently compares identical or nearly identical images (~99% match), determines which image has the highest quality (based on resolution and file size), and generates a list of lower-quality duplicates that can be safely deleted.

It is highly optimized for performance, utilizing `multiprocessing` to max out all available CPU cores when calculating image hashes. It also features a sleek progress bar in the terminal to keep track of the operation.

## Features
- **Cross-Format Detection:** Compares HEIC (iPhone photos), JPG, PNG, BMP, and GIF files.
- **Smart Quality Check:** Automatically retains the best version of an image (highest resolution and largest file size) and marks the inferior duplicates for deletion.
- **Perceptual Hashing (pHash):** Finds images that *look* similar, not just identical byte-for-byte files.
- **Multiprocessing:** Utilizes 100% of your CPU cores to process thousands of images extremely fast.
- **Progress Tracking:** Uses `tqdm` to show beautiful and informative progress bars.

## Requirements

Install the necessary dependencies using pip:

```bash
pip install pillow imagehash pillow-heif tqdm
```

*(Note: `pillow-heif` is required to process Apple's HEIC image format).*

## Usage

Run the script from the command line, providing the directory you want to scan:

```bash
python3 find_similar_images.py "/path/to/your/images"
```

### Optional Arguments:
- `--threshold`: The Hamming distance threshold for the pHash comparison. Default is `1` (approx. 99% similarity, strict matching). Use a higher number (e.g., `3`) for looser matching (approx. 95%).
- `--output`: Path to the output text file where the list of files to be deleted will be written. Default is `bilder_zum_loeschen.txt`.

Example with custom arguments:
```bash
python3 find_similar_images.py "/Volumes/My Hard Drive/Photos" --threshold 2 --output "/Users/myuser/Desktop/duplicates.txt"
```

## How it works (for AI context)
1. **Discovery:** Scans the given directory recursively for supported image files.
2. **Parallel Hashing & Quality Scoring:** Spawns a worker pool equal to the number of CPU cores. Each worker reads an image, calculates a 64-bit pHash, and computes a "quality score" based on `(width * height, filesize)`. `register_heif_opener()` is used to ensure HEIC support.
3. **Comparison:** Iterates through the calculated hashes, comparing each image against all others using Hamming distance. If the distance is less than or equal to the threshold, the images are grouped.
4. **Deduplication:** Sorts each group by the quality score descending. The top image is kept as the "best" version. The rest are marked as duplicates.
5. **Reporting:** Writes out two files:
    - A simple text file with line-by-line paths to the lower-quality duplicates, making it easy to feed into a deletion script or `xargs rm`.
    - A detailed report detailing exactly which image was kept and which were discarded for each group.