import os
import argparse
import multiprocessing
from PIL import Image
import imagehash
from pillow_heif import register_heif_opener
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor, as_completed

def process_image(filepath):
    """Liest ein einzelnes Bild und berechnet den Hash. Wird parallel auf verschiedenen CPUs ausgeführt."""
    # Opener muss im Worker-Prozess nochmal aufgerufen werden für Multiprocessing
    register_heif_opener()
    try:
        with Image.open(filepath) as img:
            h = imagehash.phash(img)
            return (h, filepath, None)
    except Exception as e:
        return (None, filepath, str(e))

def find_similar_images(directory, threshold=3):
    print(f"Scanne Verzeichnis nach Bildern: {directory}")
    
    valid_extensions = {'.jpg', '.jpeg', '.png', '.heic', '.bmp', '.gif'}
    filepaths = []
    
    # Bilder finden
    for root, _, files in os.walk(directory):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in valid_extensions:
                filepaths.append(os.path.join(root, file))
                
    total_images = len(filepaths)
    if total_images == 0:
        print("Keine Bilder in diesem Verzeichnis gefunden.")
        return []

    print(f"{total_images} Bilder gefunden.")
    
    image_data = []
    cpu_count = multiprocessing.cpu_count()
    print(f"Starte Hash-Berechnung. Nutze {cpu_count} CPU-Kerne auf 100% Volllast...")
    
    # Hashes parallel berechnen (Das lastet die CPUs aus)
    with ProcessPoolExecutor(max_workers=cpu_count) as executor:
        # Reiche alle Aufgaben ein
        futures = {executor.submit(process_image, path): path for path in filepaths}
        
        # Fortschrittsbalken in der Konsole anzeigen
        for future in tqdm(as_completed(futures), total=total_images, desc="Berechne Hashes", unit="Bild"):
            h, path, error = future.result()
            if h is not None:
                image_data.append((h, path))

    print(f"\nErfolgreich Hashes für {len(image_data)} Bilder berechnet.")
    print("Suche nach ähnlichen Bildern (Vergleiche Hashes)...")

    # Ähnliche Bilder gruppieren
    similar_groups = []
    visited = set()
    n_images = len(image_data)
    
    # Fortschrittsbalken für den Vergleich
    for i in tqdm(range(n_images), desc="Vergleiche Bilder", unit="Bild"):
        if i in visited:
            continue
            
        current_hash, current_path = image_data[i]
        current_group = [current_path]
        
        for j in range(i + 1, n_images):
            if j in visited:
                continue
                
            compare_hash, compare_path = image_data[j]
            # Hamming-Distanz berechnen
            if current_hash - compare_hash <= threshold:
                current_group.append(compare_path)
                visited.add(j)
                
        if len(current_group) > 1:
            similar_groups.append(current_group)
            
        visited.add(i)

    return similar_groups

def main():
    parser = argparse.ArgumentParser(description="Findet ähnliche Bilder (JPG, HEIC, etc.) und lastet alle CPUs aus.")
    parser.add_argument("directory", help="Verzeichnis, das nach Bildern durchsucht werden soll")
    parser.add_argument("--threshold", type=int, default=3, help="Schwellenwert für die Differenz (Standard: 3, ca. 95% Ähnlichkeit)")
    parser.add_argument("--output", default="ähnliche_bilder_bericht.txt", help="Ausgabedatei für den Bericht")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.directory):
        print(f"Fehler: Das Verzeichnis '{args.directory}' existiert nicht.")
        return

    similar_groups = find_similar_images(args.directory, args.threshold)
    
    if not similar_groups:
        print("\nKeine ähnlichen Bilder gefunden.")
        return
        
    print(f"\n{len(similar_groups)} Gruppen ähnlicher Bilder gefunden. Schreibe Bericht nach {args.output}...")
    
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("Gefundene ähnliche Bilder:\n\n")
        for i, group in enumerate(similar_groups, 1):
            f.write(f"--- Gruppe {i} ---\n")
            for path in group:
                f.write(f"{path}\n")
            f.write("\n")
            
    print("Fertig!")

if __name__ == "__main__":
    # Nötig für Multiprocessing unter macOS
    multiprocessing.set_start_method('spawn', force=True)
    main()