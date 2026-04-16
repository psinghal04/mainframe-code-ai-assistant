import os
import re
import subprocess
from pathlib import Path
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
import pandas as pd
from tqdm import tqdm

# --- CONFIGURATION ---
GIT_URL = "https://github.com/aws-samples/aws-mainframe-modernization-carddemo.git"
CLONE_DIR = "/app/data/carddemo_repo"
INPUT_DIR = "/app/data/carddemo_repo/app"
README_PATH = "/app/data/carddemo_repo/README.md"
BLOG_FILE = "/app/data/docs/aws_carddemo_blog.txt"
CHUNKS_FILE = "/app/data/semantic_chunks_combined.csv"
APP_SUBDIR = "app"
DOCUMENTATION_DIR = "/app/data/docs"
SME_NOTES_DIR = "/app/sme-notes"
BLOG_URL = "https://aws.amazon.com/blogs/opensource/introducing-open-source-aws-carddemo-for-mainframe-modernization/"

FILE_TYPES = {
    ".cbl": {"pattern": None, "label": "COBOL"},
    ".cpy": {"pattern": r"^\s*COPY\b", "label": "COPYBOOK"},
    ".bms": {"pattern": r"^\s*DFHMDI\b", "label": "BMS"},
    ".prc": {"pattern": r"^\s*PROC\b", "label": "PROC"},
    ".csd": {"pattern": r"^\s*DEFINE\b", "label": "CSD"},
    ".txt": {"pattern": r"\n\n+", "label": "TEXT"},
    ".md": {"pattern": r"^#+\s", "label": "MARKDOWN"},
    ".html": {"pattern": r"<(h\d|p|div)[^>]*>", "label": "HTML"},
}

def clone_repo(git_url: str, clone_dir: str):
    """Clone the repository."""
    print(f"Cloning repository from {git_url} to {clone_dir}...")
    if os.path.exists(clone_dir):
        print(f"Directory {clone_dir} already exists. Deleting it first...")
        subprocess.run(["rm", "-rf", clone_dir], check=True)
    subprocess.run(["git", "clone", git_url, clone_dir], check=True)

def download_blog(blog_url: str, blog_file: str):
    """Download the blog post and save as plain text."""
    if not os.path.exists(blog_file):
        print(f"Downloading blog from {blog_url}...")
        resp = requests.get(blog_url)
        soup = BeautifulSoup(resp.text, "html.parser")
        # Extract main content text
        paragraphs = soup.find_all("p")
        text = "\n\n".join(p.get_text() for p in paragraphs)
        os.makedirs(os.path.dirname(blog_file), exist_ok=True)
        with open(blog_file, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Blog saved to {blog_file}.")
    else:
        print(f"Blog already downloaded at {blog_file}.")

def download_readme(clone_dir: str, readme_path: str):
    """Copy README.md from the repo to the target location if not already present."""
    repo_readme = os.path.join(clone_dir, "README.md")
    if not os.path.exists(readme_path) and os.path.exists(repo_readme):
        print(f"Copying README.md to {readme_path}...")
        with open(repo_readme, "r", encoding="utf-8") as src, open(readme_path, "w", encoding="utf-8") as dst:
            dst.write(src.read())
    elif os.path.exists(readme_path):
        print(f"README already present at {readme_path}.")
    else:
        print(f"README.md not found in {clone_dir}.")        


def read_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except:
        return path.read_text(encoding="latin1")

def extract_program_name(content: str) -> str:
    match = re.search(r'^\s*PROGRAM-ID\s+(\w+)', content, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""

def chunk_entire_cobol_program(filepath: Path) -> Dict:
    content = read_file(filepath).strip()
    program_name = extract_program_name(content)
    return {
        "file_path": str(filepath),
        "file_type": "COBOL",
        "header": f"PROGRAM-ID {program_name}" if program_name else "COBOL Program",
        "enhanced_header": f"COBOL Program {program_name}" if program_name else "COBOL Program",
        "program_name": program_name,
        "content": content,
        "start_line": 1,
        "end_line": len(content.splitlines()),
        "source": None
    }

def semantic_chunk(content: str, pattern: str, filetype: str) -> List[Dict]:
    chunks = []
    if filetype in ["COPYBOOK", "BMS", "PROC", "CSD"]:
        lines = content.splitlines()
        start_idx, current_header = 0, ""
        for i, line in enumerate(lines):
            if re.match(pattern, line):
                if i > start_idx:
                    chunks.append({
                        "header": current_header,
                        "content": "\n".join(lines[start_idx:i]).strip(),
                        "start_line": start_idx + 1,
                        "end_line": i,
                    })
                current_header = line.strip()
                start_idx = i
        if start_idx < len(lines):
            chunks.append({
                "header": current_header,
                "content": "\n".join(lines[start_idx:]).strip(),
                "start_line": start_idx + 1,
                "end_line": len(lines),
            })
    else:
        parts = re.split(pattern, content)
        for i, part in enumerate(parts):
            chunk = part.strip()
            if chunk:
                chunks.append({
                    "header": f"Section {i+1}",
                    "content": chunk,
                    "start_line": None,
                    "end_line": None,
                })
    return chunks

def process_code_and_readme(input_dir: str, readme_path: str) -> List[Dict]:
    rows = []
    for filepath in tqdm(Path(input_dir).rglob("*")):
        ext = filepath.suffix.lower()
        if ext in FILE_TYPES:
            ftype = FILE_TYPES[ext]
            if ftype["label"] == "COBOL":
                row = chunk_entire_cobol_program(filepath)
                rows.append(row)
            else:
                content = read_file(filepath)
                chunks = semantic_chunk(content, ftype["pattern"], ftype["label"])
                for chunk in chunks:
                    rows.append({
                        "file_path": str(filepath),
                        "file_type": ftype["label"],
                        "header": chunk["header"],
                        "enhanced_header": chunk["header"],
                        "program_name": "",
                        "content": chunk["content"],
                        "start_line": chunk["start_line"],
                        "end_line": chunk["end_line"],
                        "source": None
                    })

    # Add README if present
    readme_file = Path(readme_path)
    if readme_file.exists():
        content = read_file(readme_file)
        chunks = semantic_chunk(content, FILE_TYPES[".md"]["pattern"], "MARKDOWN")
        for i, chunk in enumerate(chunks):
            rows.append({
                "file_path": str(readme_file),
                "file_type": "MARKDOWN",
                "header": chunk["header"],
                "enhanced_header": chunk["header"],
                "program_name": "",
                "content": chunk["content"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "source": "README"
            })

    return rows

def process_txt_notes(dir_path: str) -> List[Dict]:
    print(f"Processing text files in directory: {dir_path}")
    rows = []
    for path in Path(dir_path).rglob("*.txt"):
        print(f"Processing text file: {path}")
        content = read_file(path)
        parts = re.split(FILE_TYPES[".txt"]["pattern"], content)
        for i, part in enumerate(parts):
            chunk = part.strip()
            if chunk:
                rows.append({
                    "file_path": str(path),
                    "file_type": "TEXT",
                    "header": f"SME Note {i+1}",
                    "enhanced_header": f"SME Note {i+1}",
                    "program_name": "",
                    "content": chunk,
                    "start_line": None,
                    "end_line": None,
                    "source": "SME Notes"
                })
    return rows


def main():
    try:
        clone_repo(GIT_URL, CLONE_DIR)
    except Exception as e:
        print(f"❌ Error cloning repository: {e}")
        return

    try:
        download_blog(BLOG_URL, BLOG_FILE)
    except Exception as e:
        print(f"❌ Error downloading blog: {e}")
        return

    try:
        download_readme(CLONE_DIR, README_PATH)
    except Exception as e:
        print(f"❌ Error downloading/copying README: {e}")
        return

    try:
        code_chunks = process_code_and_readme(INPUT_DIR, README_PATH)
    except Exception as e:
        print(f"❌ Error processing code and README: {e}")
        return

    # Copy SME notes to documentation directory
    if os.path.exists(SME_NOTES_DIR):
        for path in Path(SME_NOTES_DIR).rglob("*.txt"):
            target_path = Path(DOCUMENTATION_DIR) / path.name
            os.makedirs(target_path.parent, exist_ok=True)
            try:
                with open(path, "r", encoding="utf-8") as src, open(target_path, "w", encoding="utf-8") as dst:
                    dst.write(src.read())
            except Exception as e:
                print(f"❌ Error copying SME note {path}: {e}")

    try:
        doc_chunks = process_txt_notes(DOCUMENTATION_DIR)
    except Exception as e:
        print(f"❌ Error processing SME notes: {e}")
        doc_chunks = []

    try:
        df = pd.DataFrame(code_chunks + doc_chunks)
        df.drop_duplicates(subset=["file_path", "content"], inplace=True)
        df.to_csv(CHUNKS_FILE, index=False)
        print(f"✅ Saved {len(df)} semantic chunks to '{CHUNKS_FILE}'")
    except Exception as e:
        print(f"❌ Error saving chunks to CSV: {e}")