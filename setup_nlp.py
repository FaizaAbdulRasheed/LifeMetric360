import textblob
import subprocess
import sys

def install_corpora():
    print("⬇️ Downloading NLP Corpora for Mood Analysis...")
    try:
        subprocess.check_call([sys.executable, "-m", "textblob.download_corpora"])
        print("✅ Success! NLP Engine is ready.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    install_corpora()