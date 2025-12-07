"""
Download YOLOv8n model for crowd detection.
Run this script once during setup to download the required model.
"""
import os
import sys
from pathlib import Path

try:
    from ultralytics import YOLO
    print("✓ Ultralytics package found")
except ImportError:
    print("✗ Ultralytics not installed. Installing...")
    os.system(f"{sys.executable} -m pip install ultralytics")
    from ultralytics import YOLO

def download_yolo_model():
    """Download YOLOv8n model if it doesn't exist."""
    model_path = Path(__file__).parent / "yolov8n.pt"
    
    if model_path.exists():
        print(f"✓ Model already exists at: {model_path}")
        return True
    
    print("Downloading YOLOv8n model (~6MB)...")
    print("This is a one-time download and may take a minute...")
    
    try:
        # This will automatically download the model
        model = YOLO("yolov8n.pt")
        print(f"✓ Model downloaded successfully to: {model_path}")
        return True
    except Exception as e:
        print(f"✗ Error downloading model: {e}")
        print("\nAlternative: Download manually from:")
        print("https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt")
        print(f"Place it in: {model_path}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("YOLOv8 Model Setup")
    print("=" * 60)
    success = download_yolo_model()
    print("=" * 60)
    if success:
        print("✓ Setup complete! You can now run the application.")
    else:
        print("✗ Setup incomplete. Please download the model manually.")
    sys.exit(0 if success else 1)
