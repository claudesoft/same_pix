# Same Pix - Fast Image Similarity Finder

This Python script is designed to rapidly find similar images across different formats (such as HEIC, JPG, PNG) within a directory. It uses perceptual hashing (pHash) to detect visual similarities, meaning it can find duplicates even if they have been resized, slightly cropped, or converted to a different format.

It is highly optimized for performance, utilizing `multiprocessing` to max out all available CPU cores when calculating image hashes. It also features a sleek progress bar in the terminal to keep track of the operation.

## Features
- **Cross-Format Detection:** Compares HEIC (iPhone photos), JPG, PNG, BMP, and GIF files.
- **Perceptual Hashing (pHash):** Finds images that *look* similar (default ~95% similarity), not just identical files.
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
- `--threshold`: The Hamming distance threshold for the pHash comparison. Default is `3` (approx. 95% similarity). Use a lower number (e.g., `2`) for stricter matching, or higher (e.g., `5`) for looser matching.
- `--output`: Path to the output text file where the groups of similar images will be written. Default is `ähnliche_bilder_bericht.txt` in the current working directory.

Example with custom arguments:
```bash
python3 find_similar_images.py "/Volumes/My Hard Drive/Photos" --threshold 4 --output "/Users/myuser/Desktop/duplicates.txt"
```

## How it works (for AI context)
1. **Discovery:** Scans the given directory recursively for supported image files.
2. **Parallel Hashing:** Spawns a worker pool equal to the number of CPU cores. Each worker reads an image and calculates a 64-bit pHash. `register_heif_opener()` is called within the worker process to ensure HEIC support is active across all processes.
3. **Comparison:** Iterates through the calculated hashes, comparing each image against all others using Hamming distance. If the distance is less than or equal to the threshold, the images are grouped together.
4. **Reporting:** Writes out a text file grouping the absolute file paths of visually similar images.