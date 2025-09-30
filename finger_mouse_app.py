import sys
import cv2
import numpy as np
import mediapipe as mp
import pyautogui
import threading
import time
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSlider, 
                               QCheckBox, QGroupBox, QSpinBox, QFrame)
from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QImage, QPixmap


class FingerMouseTracker(QObject):
    """Hand tracking and mouse control logic"""
    
    frame_updated = Signal(np.ndarray)
    
    def __init__(self):
        super().__init__()
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Camera setup
        self.cap = None
        self.running = False
        self.tracking_enabled = False
        
        # Screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Tracking parameters
        self.sensitivity = 1.0
        self.smoothing = 0.7
        self.touch_threshold = 0.05  # Distance threshold for thumb-index touch

        # Previous positions for smoothing
        self.prev_x = None
        self.prev_y = None
        # For scrolling gesture
        self.prev_scroll_y = None
        self.scroll_cooldown = 0
        self.scroll_cooldown_time = 5  # frames
        self.scrolling = False
        # Click detection
        self.click_cooldown = 0
        self.click_cooldown_time = 15  # frames
        self.prev_touch_distance = None
        
    def start_camera(self):
        """Initialize and start camera"""
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            return False
        
        # Set camera resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self.running = True
        return True
    
    def stop_camera(self):
        """Stop camera and cleanup"""
        self.running = False
        self.tracking_enabled = False
        if self.cap:
            self.cap.release()
    
    def process_frame(self):
        """Process camera frame and detect hand landmarks, including scroll gesture with all fingers except thumb"""
        if not self.cap or not self.running:
            return None
        ret, frame = self.cap.read()
        if not ret:
            return None
        # Flip frame horizontally for mirror effect
        frame = cv2.flip(frame, 1)
        h, w, c = frame.shape
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # Process with MediaPipe
        results = self.hands.process(rgb_frame)
        self.scrolling = False
        if results.multi_hand_landmarks and self.tracking_enabled:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                # Get finger landmarks
                index_tip = hand_landmarks.landmark[8]   # Index finger tip
                middle_tip = hand_landmarks.landmark[12]  # Middle finger tip
                ring_tip = hand_landmarks.landmark[16]    # Ring finger tip
                pinky_tip = hand_landmarks.landmark[20]   # Pinky finger tip
                thumb_tip = hand_landmarks.landmark[4]    # Thumb tip
                # Convert normalized coordinates to pixel coordinates
                finger_x = int(index_tip.x * w)
                finger_y = int(index_tip.y * h)
                thumb_x = int(thumb_tip.x * w)
                thumb_y = int(thumb_tip.y * h)
                # Draw finger tips
                cv2.circle(frame, (finger_x, finger_y), 8, (0, 255, 0), -1)  # Index finger - green
                cv2.circle(frame, (thumb_x, thumb_y), 8, (255, 0, 0), -1)    # Thumb - blue
                cv2.circle(frame, (int(middle_tip.x * w), int(middle_tip.y * h)), 8, (0, 255, 255), -1) # Middle - yellow
                cv2.circle(frame, (int(ring_tip.x * w), int(ring_tip.y * h)), 8, (255, 0, 255), -1)     # Ring - magenta
                cv2.circle(frame, (int(pinky_tip.x * w), int(pinky_tip.y * h)), 8, (255, 255, 0), -1)   # Pinky - cyan
                # Calculate distance between thumb and index finger (for click)
                touch_distance = np.sqrt((index_tip.x - thumb_tip.x)**2 + 
                                       (index_tip.y - thumb_tip.y)**2 + 
                                       (index_tip.z - thumb_tip.z)**2)
                # --- Scroll Gesture: All four fingers (except thumb) vertical swipe ---
                # Check if all four fingers are extended (y of tip < y of pip for each)
                index_pip = hand_landmarks.landmark[6]
                middle_pip = hand_landmarks.landmark[10]
                ring_pip = hand_landmarks.landmark[14]
                pinky_pip = hand_landmarks.landmark[18]
                fingers_extended = (
                    index_tip.y < index_pip.y and
                    middle_tip.y < middle_pip.y and
                    ring_tip.y < ring_pip.y and
                    pinky_tip.y < pinky_pip.y
                )
                # Calculate average y position of all four fingertips
                avg_y = (index_tip.y + middle_tip.y + ring_tip.y + pinky_tip.y) / 4
                if fingers_extended:
                    self.scrolling = True
                    if self.prev_scroll_y is not None and self.scroll_cooldown <= 0:
                        delta = self.prev_scroll_y - avg_y
                        if abs(delta) > 0.025:  # Threshold for movement
                            if delta > 0:
                                pyautogui.scroll(60)  # Scroll up
                                cv2.putText(frame, "SCROLL UP", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
                            else:
                                pyautogui.scroll(-60) # Scroll down
                                cv2.putText(frame, "SCROLL DOWN", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
                            self.scroll_cooldown = self.scroll_cooldown_time
                    self.prev_scroll_y = avg_y
                else:
                    self.prev_scroll_y = None
                # Map to screen coordinates using index finger
                screen_x = int(index_tip.x * self.screen_width * self.sensitivity)
                screen_y = int(index_tip.y * self.screen_height * self.sensitivity)
                # Apply smoothing
                if self.prev_x is not None and self.prev_y is not None:
                    screen_x = int(self.prev_x * self.smoothing + screen_x * (1 - self.smoothing))
                    screen_y = int(self.prev_y * self.smoothing + screen_y * (1 - self.smoothing))
                # Clamp to screen bounds
                screen_x = max(0, min(screen_x, self.screen_width - 1))
                screen_y = max(0, min(screen_y, self.screen_height - 1))
                # Move mouse cursor
                pyautogui.moveTo(screen_x, screen_y)
                # Click detection based on thumb-index finger touch (ignore if scrolling)
                if not self.scrolling and self.click_cooldown <= 0:
                    if touch_distance < self.touch_threshold:  # Fingers are touching
                        pyautogui.click()
                        self.click_cooldown = self.click_cooldown_time
                        # Visual feedback for click
                        cv2.circle(frame, (finger_x, finger_y), 20, (0, 0, 255), 3)
                        cv2.circle(frame, (thumb_x, thumb_y), 20, (0, 0, 255), 3)
                        cv2.line(frame, (finger_x, finger_y), (thumb_x, thumb_y), (0, 0, 255), 3)
                # Update previous positions
                self.prev_x = screen_x
                self.prev_y = screen_y
                self.prev_touch_distance = touch_distance
                # Display coordinates and touch distance
                cv2.putText(frame, f"Screen: ({screen_x}, {screen_y})", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"Touch Distance: {touch_distance:.3f}", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                # Show touch status
                touch_status = "TOUCHING" if touch_distance < self.touch_threshold else "NOT TOUCHING"
                touch_color = (0, 0, 255) if touch_distance < self.touch_threshold else (255, 255, 255)
                cv2.putText(frame, touch_status, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, touch_color, 2)
        # Decrement click cooldown
        if self.click_cooldown > 0:
            self.click_cooldown -= 1
        # Decrement scroll cooldown
        if self.scroll_cooldown > 0:
            self.scroll_cooldown -= 1
        # Add status text
        status = "TRACKING" if self.tracking_enabled else "PAUSED"
        color = (0, 255, 0) if self.tracking_enabled else (0, 0, 255)
        cv2.putText(frame, status, (10, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        return frame
    
    def set_sensitivity(self, value):
        """Set mouse sensitivity"""
        self.sensitivity = value / 100.0
    
    def set_smoothing(self, value):
        """Set movement smoothing"""
        self.smoothing = value / 100.0
    
    def set_touch_threshold(self, value):
        """Set touch detection threshold"""
        self.touch_threshold = value / 1000.0
    
    def toggle_tracking(self):
        """Enable/disable tracking"""
        self.tracking_enabled = not self.tracking_enabled


class FingerMouseApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.tracker = FingerMouseTracker()
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        
        self.init_ui()
        self.setup_connections()
        
    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("Finger Mouse Controller")
        self.setGeometry(100, 100, 900, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel for video
        video_layout = QVBoxLayout()
        
        # Video display
        self.video_label = QLabel()
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet("border: 2px solid black;")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setText("Camera Feed")
        video_layout.addWidget(self.video_label)
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.camera_btn = QPushButton("Start Camera")
        self.track_btn = QPushButton("Start Tracking")
        self.track_btn.setEnabled(False)
        
        button_layout.addWidget(self.camera_btn)
        button_layout.addWidget(self.track_btn)
        video_layout.addLayout(button_layout)
        
        main_layout.addLayout(video_layout, 2)
        
        # Right panel for controls
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel, 1)
        
    def create_control_panel(self):
        """Create control panel with settings"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.Box)
        layout = QVBoxLayout(panel)
        
        # Sensitivity control
        sens_group = QGroupBox("Mouse Sensitivity")
        sens_layout = QVBoxLayout(sens_group)
        
        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setRange(10, 200)
        self.sens_slider.setValue(100)
        self.sens_label = QLabel("100%")
        
        sens_layout.addWidget(QLabel("Sensitivity:"))
        sens_layout.addWidget(self.sens_slider)
        sens_layout.addWidget(self.sens_label)
        layout.addWidget(sens_group)
        
        # Smoothing control
        smooth_group = QGroupBox("Movement Smoothing")
        smooth_layout = QVBoxLayout(smooth_group)
        
        self.smooth_slider = QSlider(Qt.Horizontal)
        self.smooth_slider.setRange(0, 95)
        self.smooth_slider.setValue(70)
        self.smooth_label = QLabel("70%")
        
        smooth_layout.addWidget(QLabel("Smoothing:"))
        smooth_layout.addWidget(self.smooth_slider)
        smooth_layout.addWidget(self.smooth_label)
        layout.addWidget(smooth_group)
        
        # Touch threshold control
        touch_group = QGroupBox("Touch Detection")
        touch_layout = QVBoxLayout(touch_group)
        
        self.touch_slider = QSlider(Qt.Horizontal)
        self.touch_slider.setRange(10, 100)
        self.touch_slider.setValue(50)
        self.touch_label = QLabel("50")
        
        touch_layout.addWidget(QLabel("Threshold:"))
        touch_layout.addWidget(self.touch_slider)
        touch_layout.addWidget(self.touch_label)
        layout.addWidget(touch_group)
        
        # Status info
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel("Ready")
        self.screen_info = QLabel(f"Screen: {self.tracker.screen_width}x{self.tracker.screen_height}")
        
        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.screen_info)
        layout.addWidget(status_group)
        
        # Instructions
        instructions = QLabel("""
Instructions:
1. Click 'Start Camera' to begin
2. Position your hand in camera view
3. Click 'Start Tracking' to control mouse
4. Use index finger to move cursor
5. Touch thumb and index finger together to click
6. Adjust sensitivity and smoothing as needed
        """)
        instructions.setWordWrap(True)
        instructions.setStyleSheet("background-color: #3b3b3b; padding: 10px; border-radius: 5px;")
        layout.addWidget(instructions)
        
        layout.addStretch()
        return panel
        
    def setup_connections(self):
        """Setup signal connections"""
        self.camera_btn.clicked.connect(self.toggle_camera)
        self.track_btn.clicked.connect(self.toggle_tracking)
        
        self.sens_slider.valueChanged.connect(self.update_sensitivity)
        self.smooth_slider.valueChanged.connect(self.update_smoothing)
        self.touch_slider.valueChanged.connect(self.update_touch_threshold)
        
    def toggle_camera(self):
        """Toggle camera on/off"""
        if not self.tracker.running:
            # Start camera
            if self.tracker.start_camera():
                self.timer.start(33)  # ~30 FPS
                self.camera_btn.setText("Stop Camera")
                self.track_btn.setEnabled(True)
                self.status_label.setText("Camera Running")
            else:
                self.status_label.setText("Failed to start camera")
        else:
            # Stop camera
            self.timer.stop()
            self.tracker.stop_camera()
            self.camera_btn.setText("Start Camera")
            self.track_btn.setEnabled(False)
            self.track_btn.setText("Start Tracking")
            self.video_label.setText("Camera Feed")
            self.status_label.setText("Camera Stopped")
    
    def toggle_tracking(self):
        """Toggle mouse tracking"""
        self.tracker.toggle_tracking()
        if self.tracker.tracking_enabled:
            self.track_btn.setText("Stop Tracking")
            self.status_label.setText("Tracking Active")
        else:
            self.track_btn.setText("Start Tracking")
            self.status_label.setText("Tracking Paused")
    
    def update_sensitivity(self, value):
        """Update mouse sensitivity"""
        self.tracker.set_sensitivity(value)
        self.sens_label.setText(f"{value}%")
    
    def update_smoothing(self, value):
        """Update movement smoothing"""
        self.tracker.set_smoothing(value)
        self.smooth_label.setText(f"{value}%")
    
    def update_touch_threshold(self, value):
        """Update touch detection threshold"""
        self.tracker.set_touch_threshold(value)
        self.touch_label.setText(str(value))
    
    def update_frame(self):
        """Update video frame display"""
        frame = self.tracker.process_frame()
        if frame is not None:
            # Convert frame to Qt format
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            qt_image = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
            
            # Scale image to fit label
            pixmap = QPixmap.fromImage(qt_image)
            scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.video_label.setPixmap(scaled_pixmap)
    
    def closeEvent(self, event):
        """Handle application closing"""
        if self.tracker.running:
            self.timer.stop()
            self.tracker.stop_camera()
        event.accept()


def main():
    # Disable PyAutoGUI fail-safe (optional)
    pyautogui.FAILSAFE = False
    
    app = QApplication(sys.argv)
    window = FingerMouseApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()