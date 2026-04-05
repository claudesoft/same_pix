import os
import argparse
import multiprocessing
from PIL import Image
import imagehash
from pillow_heif import register_heif_opener
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor, as_completed

def process_image(filepath):
    """Liest ein einzelnes Bild, berechnet den Hash und ermittelt Metadaten zur Qualität."""
    # Opener muss im Worker-Prozess nochmal aufgerufen werden für Multiprocessing
    register_heif_opener()
    try:
        with Image.open(filepath) as img:
            h = imagehash.phash(img)
            width, height = img.size
            resolution = width * height
        
        filesize = os.path.getsize(filepath)
        # Qualität wird primär nach Auflösung, sekundär nach Dateigröße (weniger Komprimierung/besseres Format) bewertet
        quality_score = (resolution, filesize)
        return (h, filepath, quality_score, None)
    except Exception as e:
        return (None, filepath, None, str(e))

def find_similar_images(directory, threshold=1):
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
        return [], []

    print(f"{total_images} Bilder gefunden.")
    
    image_data = []
    cpu_count = multiprocessing.cpu_count()
    print(f"Starte Analyse (Hash & Qualität). Nutze {cpu_count} CPU-Kerne auf 100% Volllast...")
    
    # Hashes und Qualität parallel berechnen
    with ProcessPoolExecutor(max_workers=cpu_count) as executor:
        futures = {executor.submit(process_image, path): path for path in filepaths}
        
        for future in tqdm(as_completed(futures), total=total_images, desc="Analysiere Bilder", unit="Bild"):
            h, path, quality_score, error = future.result()
            if h is not None:
                image_data.append((h, path, quality_score))

    print(f"\nErfolgreich Daten für {len(image_data)} Bilder berechnet.")
    print(f"Suche nach Dubletten (max. {threshold} Bit Abweichung für >98% Ähnlichkeit)...")

    similar_groups = []
    visited = set()
    n_images = len(image_data)
    
    for i in tqdm(range(n_images), desc="Vergleiche Bilder", unit="Bild"):
        if i in visited:
            continue
            
        current_hash, current_path, current_quality = image_data[i]
        # Speichere Tuple (Qualität, Pfad) für das anschließende Sortieren
        current_group = [(current_quality, current_path)]
        
        for j in range(i + 1, n_images):
            if j in visited:
                continue
                
            compare_hash, compare_path, compare_quality = image_data[j]
            if current_hash - compare_hash <= threshold:
                current_group.append((compare_quality, compare_path))
                visited.add(j)
                
        if len(current_group) > 1:
            similar_groups.append(current_group)
            
        visited.add(i)

    # Bestimme, welche Dateien gelöscht werden können
    files_to_delete = []
    detailed_groups = []
    
    for group in similar_groups:
        # Sortiere absteigend nach Qualität (zuerst höchste Auflösung, dann höchste Dateigröße)
        group.sort(reverse=True, key=lambda x: x[0])
        
        # Das beste Bild ist das erste in der sortierten Liste
        best_image_path = group[0][1]
        
        duplicates = []
        # Alle anderen Bilder in der Gruppe wandern in die Lösch-Liste
        for i in range(1, len(group)):
            duplicate_path = group[i][1]
            files_to_delete.append(duplicate_path)
            duplicates.append(duplicate_path)
            
        detailed_groups.append({
            'best': best_image_path,
            'duplicates': duplicates
        })

    return files_to_delete, detailed_groups

def main():
    parser = argparse.ArgumentParser(description="Findet fast identische Bilder und ermittelt Dubletten zum Löschen.")
    parser.add_argument("directory", help="Verzeichnis, das nach Bildern durchsucht werden soll")
    parser.add_argument("--threshold", type=int, default=1, help="Schwellenwert für Hash-Differenz (Standard: 1, ca. 99% Ähnlichkeit)")
    parser.add_argument("--output", default="bilder_zum_loeschen.txt", help="Ausgabedatei für die Liste der zu löschenden Bilder")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.directory):
        print(f"Fehler: Das Verzeichnis '{args.directory}' existiert nicht.")
        return

    files_to_delete, detailed_groups = find_similar_images(args.directory, args.threshold)
    
    if not files_to_delete:
        print("\nKeine fast identischen Dubletten gefunden.")
        return
        
    print(f"\n{len(detailed_groups)} Gruppen identischer/sehr ähnlicher Bilder gefunden.")
    print(f"Es können insgesamt {len(files_to_delete)} überflüssige Bilder gelöscht werden.")
    print(f"Schreibe Lösch-Liste nach {args.output}...")
    
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("# Liste der Dateien, die sicher gelöscht werden können (geringere Qualität/Auflösung)\n")
        f.write("# Das jeweils beste Bild einer Gruppe (höchste Auflösung und Dateigröße) wurde beibehalten.\n\n")
        for path in files_to_delete:
            f.write(f"{path}\n")
            
    # Optional: Ein detaillierter Bericht zur manuellen Kontrolle
    report_file = args.output.replace(".txt", "_bericht.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("Detaillierter Bericht zu den gefundenen Dubletten:\n\n")
        for i, group in enumerate(detailed_groups, 1):
            f.write(f"--- Gruppe {i} ---\n")
            f.write(f"BEHALTEN (Beste Qualität): {group['best']}\n")
            for dup in group['duplicates']:
                f.write(f"LÖSCHEN  (Geringere Qual.): {dup}\n")
            f.write("\n")
            
    print(f"Fertig! Die einfache Liste der zu löschenden Bilder liegt in: {args.output}")
    print(f"Ein detaillierter Bericht (was behalten und was gelöscht wird) liegt in: {report_file}")

if __name__ == "__main__":
    # Nötig für Multiprocessing unter macOS
    multiprocessing.set_start_method('spawn', force=True)
    main()
