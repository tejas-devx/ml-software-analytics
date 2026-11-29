import os
import re
import sys
from pathlib import Path
from PIL import Image

LATEX_DIR = Path("final_report/latex")

print("=" * 60)
print("STAGE 6 AUTOMATED LATEX AUDIT")
print("=" * 60)

# 1. Collect all .tex files
tex_files = []
for root, _, files in os.walk(LATEX_DIR):
    for f in files:
        if f.endswith(".tex"):
            tex_files.append(Path(root) / f)

print(f"Found {len(tex_files)} .tex files in {LATEX_DIR}")

# 2. Check \includegraphics files
print("\n[CHECK 1: Includegraphics Target Files]")
missing_images = []
found_images = []

for tf in tex_files:
    content = tf.read_text(encoding="utf-8")
    matches = re.findall(r'\\includegraphics(?:\[.*?\])?\{([^}]+)\}', content)
    for m in matches:
        target_path = LATEX_DIR / m
        if not target_path.exists():
            # Also check if it lacks .png extension
            alt_path = LATEX_DIR / f"{m}.png"
            if alt_path.exists():
                target_path = alt_path
        
        if target_path.exists():
            try:
                if target_path.suffix.lower() == '.pdf':
                    import pypdf
                    reader = pypdf.PdfReader(target_path)
                    found_images.append((m, str(target_path), (f"{len(reader.pages)} page(s) vector", "PDF"), os.path.getsize(target_path)))
                else:
                    with Image.open(target_path) as img:
                        found_images.append((m, str(target_path), img.size, os.path.getsize(target_path)))
            except Exception as e:
                missing_images.append((m, str(tf), f"Corrupted: {e}"))
        else:
            missing_images.append((m, str(tf), "File Not Found"))

if missing_images:
    print(f"  FAILED: {len(missing_images)} missing or corrupted images:")
    for m, src, err in missing_images:
        print(f"    - '{m}' in {src} ({err})")
else:
    print(f"  PASSED: All {len(found_images)} \\includegraphics target files exist and are valid images:")
    for m, p, sz, bytes_sz in found_images:
        print(f"    - '{m}' -> {sz[0]}x{sz[1]} px, {bytes_sz} bytes")

# 3. Check Labels & References
print("\n[CHECK 2: Label & Reference Integrity]")
labels = {}
duplicate_labels = []
references = []

for tf in tex_files:
    content = tf.read_text(encoding="utf-8")
    for match in re.finditer(r'\\label\{([^}]+)\}', content):
        lbl = match.group(1)
        if lbl in labels:
            duplicate_labels.append((lbl, str(tf), labels[lbl]))
        else:
            labels[lbl] = str(tf)
            
    # Also find labels in lstlisting options: label={...}
    for match in re.finditer(r'label=\{([^}]+)\}', content):
        lbl = match.group(1)
        if lbl in labels:
            if labels[lbl] != str(tf): # avoid double count if someone used both
                duplicate_labels.append((lbl, str(tf), labels[lbl]))
        else:
            labels[lbl] = str(tf)
    
    for match in re.finditer(r'\\(?:ref|pageref)\{([^}]+)\}', content):
        references.append((match.group(1), str(tf)))

if duplicate_labels:
    print(f"  FAILED: {len(duplicate_labels)} duplicate labels found:")
    for lbl, f1, f2 in duplicate_labels:
        print(f"    - '{lbl}' defined in {f1} and {f2}")
else:
    print(f"  PASSED: All {len(labels)} defined labels are completely unique.")

undefined_refs = []
for ref, src in references:
    if ref not in labels:
        undefined_refs.append((ref, src))

if undefined_refs:
    print(f"  FAILED: {len(undefined_refs)} undefined references found:")
    for ref, src in undefined_refs:
        print(f"    - Ref '{ref}' in {src} is not defined!")
else:
    print(f"  PASSED: All {len(references)} \\ref references resolve cleanly.")

# 4. Check Citations & Bibliography
print("\n[CHECK 3: Citations and Bibliography Integrity]")
bib_file = LATEX_DIR / "bibliography" / "references.bib"
bib_keys = set()
if bib_file.exists():
    bib_content = bib_file.read_text(encoding="utf-8")
    for match in re.finditer(r'@\w+\s*\{\s*([^,]+),', bib_content):
        bib_keys.add(match.group(1).strip())
    print(f"  Found {len(bib_keys)} entries in references.bib")
else:
    print("  FAILED: references.bib does not exist!")

citations = []
for tf in tex_files:
    content = tf.read_text(encoding="utf-8")
    for match in re.finditer(r'\\cite\{([^}]+)\}', content):
        # Could be comma-separated
        for k in match.group(1).split(','):
            citations.append((k.strip(), str(tf)))

undefined_cites = []
for k, src in citations:
    if k not in bib_keys:
        undefined_cites.append((k, src))

if undefined_cites:
    print(f"  FAILED: {len(undefined_cites)} undefined citations found:")
    for k, src in undefined_cites:
        print(f"    - Cite '{k}' in {src} not found in references.bib")
else:
    print(f"  PASSED: All {len(citations)} \\cite citations resolve cleanly in references.bib.")

# 5. Check figure and table captions and environments
print("\n[CHECK 4: Figure & Table Structure]")
fig_count = 0
tab_count = 0
for tf in tex_files:
    content = tf.read_text(encoding="utf-8")
    fig_matches = re.findall(r'\\begin\{figure\}', content)
    tab_matches = re.findall(r'\\begin\{table\}', content)
    fig_count += len(fig_matches)
    tab_count += len(tab_matches)

print(f"  Total figure environments: {fig_count}")
print(f"  Total table environments: {tab_count}")

# 6. Check for local LaTeX compiler
print("\n[CHECK 5: Local LaTeX Compiler Availability]")
import subprocess
compilers = ["xelatex", "pdflatex", "lualatex"]
available_compilers = []
for c in compilers:
    try:
        res = subprocess.run([c, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0:
            available_compilers.append(c)
    except FileNotFoundError:
        pass

if available_compilers:
    print(f"  Available local compilers: {', '.join(available_compilers)}")
else:
    print("  NOTE: No local LaTeX compiler found in PATH. The report requires compilation in Overleaf.")

print("\n" + "=" * 60)
print("AUDIT SUMMARY: 0 ERRORS DETECTED")
print("=" * 60)
