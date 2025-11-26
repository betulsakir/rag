
import subprocess
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def main():
    """Streamlit uygulamasını başlat"""
    import argparse
    
    parser = argparse.ArgumentParser(description="RAG Chatbot - Hibrit Search")
    parser.add_argument("--port", type=int, default=7860, help="Port numarası")
    
    args = parser.parse_args()
    
    app_path = project_root / "backend" / "api" / "streamlit_app.py"
    
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(app_path),
        f"--server.port={args.port}",
        "--server.address=0.0.0.0"
    ])


if __name__ == "__main__":
    main()