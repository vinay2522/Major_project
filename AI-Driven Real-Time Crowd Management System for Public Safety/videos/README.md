# Video Files Directory

This directory contains video files for the crowd management system.

## Simple Setup

Just place your video files directly in this `videos/` folder:

```
videos/
<!-- ├── ground_crowd.mp4      # For Ground channel -->
├── hall_event.mp4        # For Hall channel  
├── balcony_view.mp4      # For Balcony channel
<!-- ├── lobby_entrance.mp4    # For Entrance Lobby channel -->
└── parking_exit.mp4      # For Exit Parking Area channel
```

## Supported Video Formats

- **MP4** (recommended)
- **AVI**
- **MOV**
- **MKV**
- **WebM**

## Video Requirements

- **Resolution**: Minimum 640x480, recommended 1280x720 or higher
- **Frame Rate**: 15-30 FPS
- **Duration**: Any length (system processes in real-time)
- **Content**: Videos should contain people for accurate detection

## Usage

The system will automatically load videos from this folder based on the file names:
- `ground_crowd.mp4` → Ground channel
- `hall_event.mp4` → Hall channel
- `balcony_view.mp4` → Balcony channel
- `lobby_entrance.mp4` → Entrance Lobby channel
- `parking_exit.mp4` → Exit Parking Area channel

## Notes

- Videos are processed in real-time during detection
- Large video files may require more processing power
- The system automatically handles different video formats
