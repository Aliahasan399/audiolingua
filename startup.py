"""
Startup script for AudioLingua on HF Space.
Sets up symlinks and pre-loads models before the server starts.
"""
import os
import sys
import site
import shutil


def setup_unidic():
    """Ensure MeCab can find the unidic dictionary.

    unidic-lite sometimes doesn't expose unidic.DICDIR properly.
    This function creates the attribute and ensures the dicdir exists.
    """
    packages_dir = site.getsitepackages()[0]
    unidic_dir = os.path.join(packages_dir, "unidic")
    unidic_lite_dir = os.path.join(packages_dir, "unidic_lite")
    dicdir = os.path.join(unidic_dir, "dicdir")
    
    # Step 1: Ensure the unidic/dicdir symlink exists
    if not os.path.isdir(dicdir):
        src = os.path.join(unidic_lite_dir, "dicdir")
        if os.path.isdir(src):
            os.makedirs(unidic_dir, exist_ok=True)
            try:
                os.symlink(src, dicdir)
                print(f"✓ Symlinked unidic → unidic_lite/dicdir")
            except (OSError, FileExistsError):
                shutil.copytree(src, dicdir, dirs_exist_ok=True)
                print(f"✓ Copied unidic_lite/dicdir → unidic/dicdir")
        elif os.path.isdir(unidic_lite_dir):
            # unidic_lite dir exists but no dicdir subdir — try to find it
            for entry in os.scandir(unidic_lite_dir):
                if entry.is_dir():
                    alt_src = entry.path
                    break
            else:
                alt_src = ""
            if alt_src:
                os.makedirs(unidic_dir, exist_ok=True)
                try:
                    os.symlink(alt_src, dicdir)
                except (OSError, FileExistsError):
                    shutil.copytree(alt_src, dicdir, dirs_exist_ok=True)
                print(f"✓ Symlinked unidic → {alt_src}")
    
    # Step 2: Ensure unidic.DICDIR module attribute exists
    try:
        import unidic
        if not hasattr(unidic, 'DICDIR'):
            if os.path.isdir(dicdir):
                unidic.DICDIR = dicdir
                print(f"✓ Set unidic.DICDIR = {dicdir}")
            else:
                unidic.DICDIR = os.path.join(unidic_dir, "dicdir")
                print(f"✓ Set unidic.DICDIR (fallback)")
    except ImportError:
        # unidic not importable — try unidic_lite directly
        try:
            import unidic_lite
            sys.modules['unidic'] = unidic_lite
            if hasattr(unidic_lite, 'DICDIR'):
                print(f"✓ Mapped unidic → unidic_lite (DICDIR={unidic_lite.DICDIR})")
        except ImportError:
            print("⚠ unidic-lite not installed — Japanese TTS will fail")
    
    # Step 3: Set environment variable for MeCab
    if os.path.isdir(dicdir):
        os.environ["MECABRC"] = os.path.join(dicdir, "mecabrc")
        print(f"✓ MECABRC set")


def download_nltk_data():
    """Download required NLTK data for English text processing."""
    import nltk
    for pkg in ["averaged_perceptron_tagger_eng", "cmudict"]:
        try:
            nltk.download(pkg, quiet=True)
            print(f"✓ NLTK data: {pkg}")
        except Exception:
            print(f"⚠ NLTK data: {pkg} failed")


def main():
    print("🚀 AudioLingua startup...")
    setup_unidic()
    download_nltk_data()
    print("✅ Startup complete. Launching server...")


if __name__ == "__main__":
    main()
