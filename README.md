# Finger Mouse Controller

A GUI-based Python application that uses computer vision to track finger movements and control the mouse cursor. Built with PySide6, OpenCV, and MediaPipe.

## Features

- **Real-time Hand Tracking**: Uses MediaPipe to detect and track hand landmarks
- **Mouse Cursor Control**: Maps finger tip movement to screen coordinates
- **Touch-based Click Detection**: Triggers mouse clicks when thumb and index finger touch together
- **Adjustable Settings**: 
  - Mouse sensitivity control
  - Movement smoothing
  - Touch detection threshold
- **Visual Feedback**: Live camera feed with hand landmarks and touch status indicators
- **User-friendly GUI**: Clean interface with toggle controls and real-time settings

## Requirements

- Python 3.8+
- Webcam/Camera
- Windows/macOS/Linux

## Installation

1. Clone or download this repository
2. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Run the application:
   ```bash
   python finger_mouse_app.py
   ```

2. **Starting the Application**:
   - Click "Start Camera" to initialize the webcam (this button toggles between start/stop)
   - Position your hand in the camera view
   - Click "Start Tracking" to begin mouse control

3. **Controlling the Mouse**:
   - **Move Cursor**: Move your index finger around in the camera view
   - **Click**: Touch your thumb and index finger together to trigger a left click
   - **Stop Tracking**: Click "Stop Tracking" to pause mouse control

4. **Adjusting Settings**:
   - **Sensitivity**: Controls how much the cursor moves relative to finger movement
   - **Smoothing**: Reduces jittery movements (higher = smoother but less responsive)
   - **Touch Threshold**: Adjusts how close thumb and index finger need to be to trigger a click

## How It Works

1. **Hand Detection**: MediaPipe detects hand landmarks in real-time from the camera feed
2. **Finger Tracking**: The application tracks both index finger tip (landmark 8) and thumb tip (landmark 4)
3. **Coordinate Mapping**: Index finger position is mapped from camera coordinates to screen coordinates
4. **Movement Smoothing**: Previous positions are used to smooth out jittery movements
5. **Touch Detection**: 3D distance between thumb and index finger tips is calculated to detect touch
6. **Mouse Control**: PyAutoGUI handles actual mouse movement and clicking

## Technical Details

- **Camera Resolution**: 640x480 (adjustable in code)
- **Frame Rate**: ~30 FPS
- **Hand Detection Confidence**: 70% minimum
- **Tracking Confidence**: 50% minimum
- **Click Cooldown**: 15 frames to prevent multiple rapid clicks
- **Touch Detection**: 3D Euclidean distance between thumb and index finger tips

## Troubleshooting

- **Camera not working**: Make sure no other application is using the camera
- **Poor tracking**: Ensure good lighting and clear hand visibility
- **Cursor too sensitive**: Reduce sensitivity in the control panel
- **Clicks not registering**: Adjust touch threshold or ensure proper thumb-index finger contact
- **Jittery movement**: Increase smoothing percentage
- **False clicks**: Increase touch threshold to require closer finger contact

## Safety Features

- PyAutoGUI fail-safe is disabled by default (can be re-enabled in code)
- Tracking can be paused without stopping the camera
- Touch cooldown prevents accidental rapid clicking
- Camera can be toggled on/off with a single button

## Customization

You can modify the following in the code:
- Camera resolution and frame rate
- Hand detection parameters
- Screen coordinate mapping
- Touch detection algorithm and threshold
- Visual feedback elements

## License

This project is open source and available under the MIT License.