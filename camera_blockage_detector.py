import cv2
import numpy as np
import time
import logging
from datetime import datetime
import os
import threading
import sys

# Try to import audio libraries
try:
    import winsound  # Windows
    AUDIO_AVAILABLE = 'windows'
except ImportError:
    try:
        import subprocess
        # Test if we can use system beep on Unix/Linux
        subprocess.run(['which', 'beep'], capture_output=True, check=True)
        AUDIO_AVAILABLE = 'unix'
    except (ImportError, subprocess.CalledProcessError):
        try:
            import os
            # Try using built-in system bell
            AUDIO_AVAILABLE = 'bell'
        except:
            AUDIO_AVAILABLE = None

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('blockage_detector.log')
    ]
)
logger = logging.getLogger(__name__)


class AudioAlert:
    """Handle audio alerts for different platforms"""

    def __init__(self):
        self.audio_system = AUDIO_AVAILABLE
        self.alert_thread = None
        self.alert_active = False
        self.stop_alert = False
        logger.info(f"🔊 Audio system: {self.audio_system}")

    def start_continuous_alert(self):
        """Start continuous alert sound for permanent blockage"""
        if self.alert_active:
            return  # Already running

        self.alert_active = True
        self.stop_alert = False

        try:
            if self.audio_system == 'windows':
                self.alert_thread = threading.Thread(target=self._windows_continuous_alert, daemon=True)
            elif self.audio_system == 'unix':
                self.alert_thread = threading.Thread(target=self._unix_continuous_alert, daemon=True)
            elif self.audio_system == 'bell':
                self.alert_thread = threading.Thread(target=self._bell_continuous_alert, daemon=True)
            else:
                logger.warning("🔇 No audio system available - visual alerts only")
                return

            self.alert_thread.start()
            logger.info("🔊 Continuous audio alert started")
        except Exception as e:
            logger.error(f"❌ Audio alert failed: {e}")
            self.alert_active = False

    def stop_continuous_alert(self):
        """Stop continuous alert sound"""
        if self.alert_active:
            self.stop_alert = True
            self.alert_active = False
            logger.info("🔇 Continuous audio alert stopped")

    def play_single_alert(self):
        """Play single alert sound for testing"""
        try:
            if self.audio_system == 'windows':
                threading.Thread(target=self._windows_single_alert, daemon=True).start()
            elif self.audio_system == 'unix':
                threading.Thread(target=self._unix_single_alert, daemon=True).start()
            elif self.audio_system == 'bell':
                threading.Thread(target=self._bell_single_alert, daemon=True).start()
        except Exception as e:
            logger.error(f"❌ Single audio alert failed: {e}")

    def _windows_continuous_alert(self):
        """Windows continuous alert sound"""
        try:
            while not self.stop_alert:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                time.sleep(1.5)  # Beep every 1.5 seconds
        except Exception as e:
            logger.error(f"Windows continuous audio error: {e}")
        finally:
            self.alert_active = False

    def _unix_continuous_alert(self):
        """Unix/Linux continuous alert sound"""
        try:
            while not self.stop_alert:
                subprocess.run(['beep', '-f', '800', '-l', '300'],
                               capture_output=True, check=False)
                time.sleep(1.5)  # Beep every 1.5 seconds
        except Exception as e:
            logger.error(f"Unix continuous audio error: {e}")
        finally:
            self.alert_active = False

    def _bell_continuous_alert(self):
        """System bell continuous alert"""
        try:
            while not self.stop_alert:
                print('\a', end='', flush=True)  # System bell
                time.sleep(1.5)  # Beep every 1.5 seconds
        except Exception as e:
            logger.error(f"Bell continuous audio error: {e}")
        finally:
            self.alert_active = False

    def _windows_single_alert(self):
        """Windows single alert sound"""
        try:
            for i in range(3):
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                time.sleep(0.5)
        except Exception as e:
            logger.error(f"Windows single audio error: {e}")

    def _unix_single_alert(self):
        """Unix/Linux single alert sound"""
        try:
            for i in range(3):
                subprocess.run(['beep', '-f', '800', '-l', '200'],
                               capture_output=True, check=False)
                time.sleep(0.3)
        except Exception as e:
            logger.error(f"Unix single audio error: {e}")

    def _bell_single_alert(self):
        """System bell single alert"""
        try:
            for i in range(3):
                print('\a', end='', flush=True)  # System bell
                time.sleep(0.5)
        except Exception as e:
            logger.error(f"Bell single audio error: {e}")


class VideoRecorder:
    """Handle video recording functionality"""

    def __init__(self, fps=30, frame_size=(640, 480)):
        self.fps = fps
        self.frame_size = frame_size
        self.is_recording = False
        self.video_writer = None
        self.current_filename = None
        self.recording_start_time = None
        self.auto_record_on_permanent = True
        self.manual_recording = False
        
        # Create recordings directory
        os.makedirs("recordings", exist_ok=True)
        logger.info(f"🎬 Video recorder initialized - {fps} FPS, {frame_size}")

    def start_recording(self, reason="manual", event_type="unknown"):
        """Start video recording"""
        if self.is_recording:
            logger.warning("⚠️  Already recording, ignoring start request")
            return False

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_filename = f"blockage_{event_type}_{reason}_{timestamp}.mp4"
        filepath = os.path.join("recordings", self.current_filename)

        try:
            # Use MP4V codec for better compatibility
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.video_writer = cv2.VideoWriter(filepath, fourcc, self.fps, self.frame_size)
            
            if not self.video_writer.isOpened():
                logger.error("❌ Failed to initialize video writer")
                return False

            self.is_recording = True
            self.recording_start_time = time.time()
            self.manual_recording = (reason == "manual")
            
            logger.info(f"🔴 Recording started: {self.current_filename} ({reason})")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to start recording: {e}")
            return False

    def stop_recording(self):
        """Stop video recording"""
        if not self.is_recording:
            return False

        try:
            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None

            recording_duration = time.time() - self.recording_start_time if self.recording_start_time else 0
            
            logger.info(f"⏹️  Recording stopped: {self.current_filename} (Duration: {recording_duration:.1f}s)")
            
            # Reset state
            self.is_recording = False
            self.recording_start_time = None
            self.manual_recording = False
            
            return True

        except Exception as e:
            logger.error(f"❌ Failed to stop recording: {e}")
            return False

    def write_frame(self, frame):
        """Write frame to video file"""
        if self.is_recording and self.video_writer:
            try:
                # Ensure frame is the correct size
                if frame.shape[:2] != (self.frame_size[1], self.frame_size[0]):
                    frame = cv2.resize(frame, self.frame_size)
                
                self.video_writer.write(frame)
                return True
            except Exception as e:
                logger.error(f"❌ Failed to write frame: {e}")
                return False
        return False

    def get_recording_status(self):
        """Get current recording status information"""
        if not self.is_recording:
            return {
                'status': 'stopped',
                'duration': 0,
                'filename': None,
                'type': None
            }

        duration = time.time() - self.recording_start_time if self.recording_start_time else 0
        return {
            'status': 'recording',
            'duration': duration,
            'filename': self.current_filename,
            'type': 'manual' if self.manual_recording else 'auto'
        }


class ManualBlockageDetector:
    """
    Simple camera blockage detector based on timing and image analysis
    Now includes video recording capabilities

    Detection Logic:
    - Analyzes brightness, contrast, and blur to detect blockages
    - Uses timing to classify as temporary (≤2s) or permanent (>2s)
    - Automatically records videos during permanent blockages
    - Manual recording available via hotkey
    - No machine learning or training required
    """

    def __init__(self, temp_threshold=2.0, sensitivity='high'):
        """
        Initialize the detector

        Args:
            temp_threshold (float): Time threshold for temporary vs permanent (seconds)
            sensitivity (str): Detection sensitivity - 'low', 'medium', 'high'
        """
        # Set detection thresholds based on sensitivity
        if sensitivity.lower() == 'low':
            self.DARKNESS_THRESHOLD = 30
            self.BLUR_THRESHOLD = 50
            self.CONTRAST_THRESHOLD = 10
        elif sensitivity.lower() == 'high':
            self.DARKNESS_THRESHOLD = 70
            self.BLUR_THRESHOLD = 150
            self.CONTRAST_THRESHOLD = 25
        else:  # medium (default)
            self.DARKNESS_THRESHOLD = 50
            self.BLUR_THRESHOLD = 100
            self.CONTRAST_THRESHOLD = 15

        # Timing thresholds
        self.TEMPORARY_THRESHOLD = temp_threshold
        self.PERMANENT_THRESHOLD = temp_threshold

        # State tracking
        self.blockage_start_time = None
        self.is_blocked = False
        self.current_status = "Clear"
        self.blockage_duration = 0.0
        self.last_alert_time = 0
        self.permanent_alert_sent = False

        # Detection history for stability
        self.detection_history = []
        self.HISTORY_SIZE = 8  # Number of frames to average

        # Statistics
        self.total_temporary_blocks = 0
        self.total_permanent_blocks = 0
        self.total_recordings = 0
        self.session_start_time = time.time()

        # Audio alert system
        self.audio_alert = AudioAlert()

        # Video recording system
        self.video_recorder = VideoRecorder()
        # Remove auto-recording - only manual control now
        self.manual_recording_active = False

        logger.info("🔧 Manual Blockage Detector Initialized")
        logger.info(f"⏱️  Temporary threshold: {self.TEMPORARY_THRESHOLD}s")
        logger.info(f"🎯 Sensitivity: {sensitivity}")
        logger.info(f"🎬 Recording: Manual control only")
        logger.info(
            f"📊 Thresholds - Dark: {self.DARKNESS_THRESHOLD}, Blur: {self.BLUR_THRESHOLD}, Contrast: {self.CONTRAST_THRESHOLD}")

    def analyze_frame(self, frame):
        """
        Analyze frame to determine if it's blocked

        Args:
            frame: Input video frame (BGR format)

        Returns:
            tuple: (is_blocked, analysis_dict)
        """
        # Convert to grayscale for analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Calculate image statistics
        brightness = np.mean(gray)
        contrast = np.std(gray)

        # Calculate blur using Laplacian variance
        blur_measure = cv2.Laplacian(gray, cv2.CV_64F).var()

        # Edge detection for additional analysis
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])

        # Determine blockage based on multiple criteria
        is_dark = brightness < self.DARKNESS_THRESHOLD
        is_blurry = blur_measure < self.BLUR_THRESHOLD
        is_low_contrast = contrast < self.CONTRAST_THRESHOLD
        is_few_edges = edge_density < 0.01  # Very few edges detected

        # Combine criteria - frame is blocked if multiple conditions are met
        blockage_score = sum([is_dark, is_blurry, is_low_contrast, is_few_edges])
        frame_blocked = blockage_score >= 2  # At least 2 out of 4 criteria

        analysis = {
            'brightness': brightness,
            'contrast': contrast,
            'blur': blur_measure,
            'edge_density': edge_density,
            'is_dark': is_dark,
            'is_blurry': is_blurry,
            'is_low_contrast': is_low_contrast,
            'is_few_edges': is_few_edges,
            'blockage_score': blockage_score
        }

        return frame_blocked, analysis

    def update_detection_state(self, frame_blocked, current_time):
        """
        Update detection state based on timing

        Args:
            frame_blocked (bool): Whether current frame appears blocked
            current_time (float): Current timestamp
        """
        # Add to history for temporal stability
        self.detection_history.append(frame_blocked)
        if len(self.detection_history) > self.HISTORY_SIZE:
            self.detection_history.pop(0)

        # Use majority vote for stable detection
        blocked_votes = sum(self.detection_history)
        stable_blocked = blocked_votes > len(self.detection_history) // 2

        if stable_blocked and not self.is_blocked:
            # Blockage just started
            self.blockage_start_time = current_time
            self.is_blocked = True
            self.current_status = "Detecting..."
            self.permanent_alert_sent = False
            logger.info("🔍 Blockage detected - analyzing duration...")

        elif stable_blocked and self.is_blocked:
            # Blockage continuing - update duration and status
            self.blockage_duration = current_time - self.blockage_start_time

            if self.blockage_duration <= self.TEMPORARY_THRESHOLD:
                self.current_status = "Temporary Blockage"
            else:
                if self.current_status != "Permanent Blockage":
                    # Just became permanent
                    self.current_status = "Permanent Blockage"
                    self.total_permanent_blocks += 1
                    logger.warning(f"🚨 PERMANENT blockage detected! Duration: {self.blockage_duration:.1f}s")

                    # Start continuous audio alert for permanent blockage
                    if not self.permanent_alert_sent:
                        logger.info("🔊 Starting continuous permanent blockage alert...")
                        self.audio_alert.start_continuous_alert()
                        self.permanent_alert_sent = True

        elif not stable_blocked and self.is_blocked:
            # Blockage ended - log final duration and type
            final_duration = current_time - self.blockage_start_time

            if final_duration <= self.TEMPORARY_THRESHOLD:
                self.total_temporary_blocks += 1
                logger.info(f"✅ Temporary blockage cleared (Duration: {final_duration:.1f}s)")
            else:
                logger.info(f"✅ Permanent blockage cleared (Duration: {final_duration:.1f}s)")
                # Stop continuous audio alert
                self.audio_alert.stop_continuous_alert()

            # Reset state
            self.is_blocked = False
            self.blockage_start_time = None
            self.blockage_duration = 0.0
            self.current_status = "Clear"
            self.permanent_alert_sent = False

        elif not stable_blocked and not self.is_blocked:
            # No blockage detected
            self.current_status = "Clear"
            self.blockage_duration = 0.0

    def get_status_info(self):
        """Get current status information for display"""
        if self.current_status == "Clear":
            return {
                'color': (0, 255, 0),  # Green
                'alert': "✅ NORMAL",
                'description': "Camera view is clear"
            }
        elif self.current_status == "Detecting...":
            return {
                'color': (0, 255, 255),  # Yellow
                'alert': "🔍 ANALYZING",
                'description': "Blockage detected, analyzing..."
            }
        elif self.current_status == "Temporary Blockage":
            return {
                'color': (0, 165, 255),  # Orange
                'alert': "⚠️  TEMPORARY",
                'description': f"Temporary blockage ({self.blockage_duration:.1f}s)"
            }
        elif self.current_status == "Permanent Blockage":
            return {
                'color': (0, 0, 255),  # Red
                'alert': "🚨 PERMANENT",
                'description': f"Permanent blockage ({self.blockage_duration:.1f}s) - CONTINUOUS ALERT!"
            }
        else:
            return {
                'color': (255, 255, 255),  # White
                'alert': "❓ UNKNOWN",
                'description': "Unknown status"
            }

    def draw_interface(self, frame, analysis, fps, frame_count):
        """Draw the user interface on the frame"""
        status_info = self.get_status_info()
        color = status_info['color']

        # Create semi-transparent overlay for text background
        overlay = frame.copy()

        # Main status panel (expanded for more recording info)
        cv2.rectangle(overlay, (10, 10), (630, 240), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)

        # Main status display
        cv2.putText(frame, status_info['alert'], (25, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, color, 3)
        cv2.putText(frame, f"Status: {self.current_status}", (25, 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        cv2.putText(frame, status_info['description'], (25, 110),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        # Recording status with detailed information
        recording_status = self.video_recorder.get_recording_status()
        if recording_status['status'] == 'recording':
            rec_color = (0, 0, 255)  # Red for recording
            rec_text = f"🔴 RECORDING {recording_status['duration']:.1f}s - CAPTURING ALL FRAMES"
            cv2.putText(frame, rec_text, (25, 135),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, rec_color, 2)
            # Show filename being recorded
            filename_text = f"File: {recording_status['filename']}"
            cv2.putText(frame, filename_text, (25, 155),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            # Show what's being captured
            capture_info = "Recording: Analysis + Temporary + Permanent + Normal frames"
            cv2.putText(frame, capture_info, (25, 175),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100, 255, 100), 1)
        else:
            cv2.putText(frame, "⚪ Not Recording - Press 'V' to capture ALL detection frames", (25, 135),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
            cv2.putText(frame, "Will record: Normal view, Analysis, Temporary & Permanent blockages", (25, 155),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (120, 120, 120), 1)

        # Audio system info  
        audio_status = f"Audio: {self.audio_alert.audio_system if self.audio_alert.audio_system else 'None'}"
        cv2.putText(frame, audio_status, (25, 195),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 200, 150), 1)

        # Session statistics
        session_time = time.time() - self.session_start_time
        stats_text = f"Session: {session_time / 60:.1f}min | Temp: {self.total_temporary_blocks} | Perm: {self.total_permanent_blocks} | Videos: {self.total_recordings}"
        cv2.putText(frame, stats_text, (25, 215),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)

        # Status indicator circle
        indicator_center = (580, 70)
        cv2.circle(frame, indicator_center, 30, color, -1)
        cv2.circle(frame, indicator_center, 32, (255, 255, 255), 2)

        # Add status icon in circle
        if self.current_status == "Clear":
            cv2.putText(frame, "OK", (565, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        elif "Temporary" in self.current_status:
            cv2.putText(frame, "T", (575, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        elif "Permanent" in self.current_status:
            cv2.putText(frame, "P", (575, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        # Recording indicator
        if recording_status['status'] == 'recording':
            # Blinking red dot for recording
            if int(time.time() * 4) % 2:  # Blink every 0.25 seconds
                cv2.circle(frame, (580, 30), 8, (0, 0, 255), -1)
            cv2.putText(frame, "REC", (565, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

        # Enhanced blinking alert border for permanent blockages
        if self.is_blocked:
            blink_speed = 6 if "Permanent" in self.current_status else 4
            if int(time.time() * blink_speed) % 2:  # Variable blink speed
                thickness = 8 if "Permanent" in self.current_status else 3
                cv2.rectangle(frame, (5, 5), (frame.shape[1] - 5, frame.shape[0] - 5), color, thickness)

                # Additional visual alert for permanent blockage
                if "Permanent" in self.current_status:
                    # Add pulsing red overlay
                    pulse_overlay = frame.copy()
                    cv2.rectangle(pulse_overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 255), -1)
                    alpha = 0.1 + 0.1 * np.sin(time.time() * 8)  # Pulsing effect
                    cv2.addWeighted(pulse_overlay, alpha, frame, 1 - alpha, 0, frame)

        # Bottom info bar (expanded)
        info_bg_start = (0, frame.shape[0] - 60)
        info_bg_end = (frame.shape[1], frame.shape[0])
        cv2.rectangle(frame, info_bg_start, info_bg_end, (0, 0, 0), -1)

        # Performance info
        cv2.putText(frame, f"FPS: {fps:.1f} | Frames: {frame_count} | Sensitivity: High | Audio: Enabled | Manual Recording Only",
                    (15, frame.shape[0] - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Controls - simplified for manual recording only
        cv2.putText(frame, "Controls: Q=Quit | R=Reset | S=Screenshot | V=Start/Stop Recording | T=Test | A=Audio Test | D=Debug",
                    (15, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    def save_screenshot(self, frame):
        """Save current frame as screenshot"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        status_clean = self.current_status.replace(" ", "_").lower()
        filename = f"blockage_{status_clean}_{timestamp}.jpg"

        # Create screenshots directory if it doesn't exist
        os.makedirs("screenshots", exist_ok=True)
        filepath = os.path.join("screenshots", filename)

        cv2.imwrite(filepath, frame)
        logger.info(f"📸 Screenshot saved: {filepath}")
        return filepath

    def run_detection(self, camera_index=0, show_debug=False):
        """
        Run real-time blockage detection with video recording

        Args:
            camera_index (int): Camera device index
            show_debug (bool): Show debug information
        """
        logger.info("🎥 Initializing camera...")

        # Initialize camera with different backends for compatibility
        cap = None
        for backend in [cv2.CAP_DSHOW, cv2.CAP_V4L2, cv2.CAP_ANY]:
            try:
                cap = cv2.VideoCapture(camera_index, backend)
                if cap.isOpened():
                    logger.info(f"✅ Camera opened with backend: {backend}")
                    break
                cap.release()
            except:
                continue

        if not cap or not cap.isOpened():
            logger.error(f"❌ Could not open camera {camera_index}")
            logger.info("💡 Try different camera indices: 0, 1, 2...")
            return False

        # Optimize camera settings
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency

        # Get actual camera properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        target_fps = int(cap.get(cv2.CAP_PROP_FPS))

        # Update video recorder with actual camera settings
        self.video_recorder.frame_size = (width, height)
        self.video_recorder.fps = target_fps

        logger.info(f"📷 Camera: {width}x{height} @ {target_fps}FPS")
        logger.info("🚀 Starting blockage detection with video recording...")

        # Print testing instructions
        print("\n" + "=" * 70)
        print("🧪 TESTING INSTRUCTIONS:")
        print("1. Normal view → Should show '✅ NORMAL' status")
        print("2. Cover lens briefly (1-2 seconds) → '⚠️ TEMPORARY' blockage")
        print("3. Cover lens longer (>2 seconds) → '🚨 PERMANENT' blockage + AUDIO + AUTO-RECORD")
        print("4. Press 'V' for manual recording, SPACE to stop recording")
        print("5. Press 'G' to toggle auto-recording on/off")
        print("🔊 Audio alerts will play continuously every 1.5s for permanent blockages!")
        print("🎬 Videos saved to 'recordings/' folder in MP4 format")
        print("=" * 70)

        frame_count = 0
        start_time = time.time()
        fps_counter = []

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    logger.error("❌ Failed to capture frame")
                    break

                frame_count += 1
                current_time = time.time()

                # Calculate FPS
                fps_counter.append(current_time)
                if len(fps_counter) > 30:  # Keep last 30 frame times
                    fps_counter.pop(0)
                fps = len(fps_counter) / (fps_counter[-1] - fps_counter[0]) if len(fps_counter) > 1 else 0

                # Analyze current frame
                frame_blocked, analysis = self.analyze_frame(frame)

                # Update detection state
                self.update_detection_state(frame_blocked, current_time)

                # Draw interface
                self.draw_interface(frame, analysis, fps, frame_count)

                # IMPORTANT: Always write frame to video if recording is active
                # This ensures ALL frames are captured including analysis, temporary blockages, etc.
                if self.video_recorder.is_recording:
                    self.video_recorder.write_frame(frame)

                # Debug information (if enabled)
                if show_debug:
                    debug_text = f"Blocked: {frame_blocked} | History: {sum(self.detection_history)}/{len(self.detection_history)}"
                    cv2.putText(frame, debug_text, (10, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

                # Show the frame
                window_title = f"🎥 Camera Blockage Detector - {self.current_status}"
                cv2.imshow(window_title, frame)

                # Handle key presses
                key = cv2.waitKey(1) & 0xFF

                if key == ord('q'):
                    logger.info("🛑 Stopping detection...")
                    break
                elif key == ord('r'):
                    # Reset detection state
                    self.is_blocked = False
                    self.blockage_start_time = None
                    self.blockage_duration = 0.0
                    self.current_status = "Clear"
                    self.detection_history.clear()
                    self.permanent_alert_sent = False
                    # Stop any active alerts
                    self.audio_alert.stop_continuous_alert()
                    # Stop recording if active
                    if self.video_recorder.is_recording:
                        self.video_recorder.stop_recording()
                        print("⏹️  Recording stopped due to reset")
                    logger.info("🔄 Detection state reset")
                elif key == ord('s'):
                    # Save screenshot
                    filepath = self.save_screenshot(frame)
                    print(f"📸 Screenshot saved: {filepath}")
                elif key == ord('v'):
                    # Toggle manual recording - captures ALL frames including analysis
                    if self.video_recorder.is_recording:
                        # Stop current recording
                        self.video_recorder.stop_recording()
                        print("⏹️  Recording stopped - All detection frames have been saved")
                        logger.info("⏹️  Manual recording stopped")
                    else:
                        # Start new recording - will capture every single frame
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        if self.video_recorder.start_recording("manual", f"full_analysis_{timestamp}"):
                            self.total_recordings += 1
                            print("🔴 Recording started - Capturing ALL frames:")
                            print("   ✅ Normal camera view frames")
                            print("   🔍 Analysis/Detecting frames") 
                            print("   ⚠️  Temporary blockage frames")
                            print("   🚨 Permanent blockage frames")
                            print("   📊 All interface overlays and status changes")
                            logger.info("🔴 Full analysis recording started - capturing all detection states")
                        else:
                            print("❌ Failed to start recording")
                            logger.error("❌ Failed to start manual recording")
                elif key == ord(' '):  # Spacebar - removed, V key handles everything now
                    pass
                elif key == ord('t'):
                    # Test mode - simulate blockage
                    logger.info("🧪 Test mode: Simulating 3-second blockage...")
                    for i in range(90):  # 3 seconds at 30 FPS
                        self.update_detection_state(True, time.time())
                        time.sleep(0.033)  # ~30 FPS
                elif key == ord('d'):
                    # Toggle debug mode
                    show_debug = not show_debug
                    logger.info(f"🐛 Debug mode: {'ON' if show_debug else 'OFF'}")
                elif key == ord('a'):
                    # Test audio alert
                    logger.info("🔊 Testing single audio alert...")
                    self.audio_alert.play_single_alert()

        except KeyboardInterrupt:
            logger.info("⚠️  Detection interrupted by user")
        except Exception as e:
            logger.error(f"❌ Detection error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Cleanup
            if cap:
                cap.release()
            cv2.destroyAllWindows()

            # Stop any active alerts and recordings
            self.audio_alert.stop_continuous_alert()
            if self.video_recorder.is_recording:
                self.video_recorder.stop_recording()

            # Print session summary
            total_time = time.time() - start_time
            self.print_session_summary(total_time, frame_count)

        return True

    def print_session_summary(self, total_time, frame_count):
        """Print session summary"""
        print("\n" + "=" * 60)
        print("📊 DETECTION SESSION SUMMARY")
        print("=" * 60)
        print(f"⏱️  Session Duration: {total_time / 60:.1f} minutes")
        print(f"🎬 Total Frames: {frame_count:,}")
        print(f"📈 Average FPS: {frame_count / total_time:.1f}")
        print(f"⚠️  Temporary Blockages: {self.total_temporary_blocks}")
        print(f"🚨 Permanent Blockages: {self.total_permanent_blocks}")
        print(f"🎯 Total Detections: {self.total_temporary_blocks + self.total_permanent_blocks}")
        print(f"🎬 Total Recordings: {self.total_recordings}")
        if total_time > 60:
            detection_rate = (self.total_temporary_blocks + self.total_permanent_blocks) / (total_time / 60)
            print(f"📊 Detection Rate: {detection_rate:.1f} per minute")
        print(f"🔊 Audio System: {self.audio_alert.audio_system}")
        print(f"📁 Recordings saved to: recordings/ folder")
        print("=" * 60)


def main():
    """Main application entry point"""
    print("🎥 CAMERA BLOCKAGE DETECTOR WITH MANUAL VIDEO RECORDING")
    print("=" * 70)
    print("⏱️  DETECTION RULES:")
    print("   • Blockage ≤ 2 seconds = Temporary Blockage")
    print("   • Blockage > 2 seconds = Permanent Blockage + AUDIO ALERT")
    print("   • No AI/ML required - Pure rule-based detection")
    print("   • High sensitivity enabled by default")
    print("🔊 AUDIO ALERTS:")
    print("   • System sounds for permanent blockages")
    print("   • Works on Windows, Linux, and macOS")
    print("🎬 VIDEO RECORDING:")
    print("   • Manual recording only - Press 'V' to start/stop")
    print("   • Records ALL frames: Normal, Analysis, Temporary & Permanent blockages")
    print("   • Captures complete detection process with full interface")
    print("   • Videos saved as MP4 in recordings/ folder")
    print("   • Every single frame is recorded once you press 'V'")
    print("=" * 70)

    # Configuration options - simplified
    try:
        camera_input = input("\n📷 Enter camera index (0 for default, 1 for USB): ").strip()
        camera_index = int(camera_input) if camera_input else 0
        print(f"Using camera index: {camera_index}")
    except ValueError:
        camera_index = 0
        print("Invalid input. Using default camera index: 0")

    # Default values
    temp_threshold = 2.0
    sensitivity = 'high'
    show_debug = False

    print(f"⏱️  Temporary threshold: {temp_threshold}s (default)")
    print(f"🎯 Sensitivity: {sensitivity} (default)")
    print(f"🐛 Debug mode: {'ON' if show_debug else 'OFF'} (default)")

    print("\n🚀 Initializing detector...")
    print("💡 TESTING TIP: Cover your camera lens to test detection!")
    print("   - Quick cover (≤2s) = Temporary blockage")
    print("   - Long cover (>2s) = Permanent blockage + AUDIO ALERT")
    print("🔊 Audio will beep every 1.5 seconds during permanent blockage!")
    print("\n🎮 CONTROLS:")
    print("   V = Start/Stop recording (captures ALL detection frames)")
    print("   S = Save screenshot")
    print("   A = Test audio alert")
    print("   R = Reset detector")
    print("   Q = Quit")
    print("\n🎬 WHAT GETS RECORDED:")
    print("   ✅ Normal camera view with green status")
    print("   🔍 Analysis phase with yellow 'ANALYZING' status") 
    print("   ⚠️  Temporary blockages with orange status")
    print("   🚨 Permanent blockages with red status and audio alerts")
    print("   📊 All interface changes, statistics, and visual effects")
    print("   🎯 Complete detection workflow from start to finish")

    # Create and run detector
    detector = ManualBlockageDetector(
        temp_threshold=temp_threshold,
        sensitivity=sensitivity
    )

    success = detector.run_detection(
        camera_index=camera_index,
        show_debug=show_debug
    )

    if not success:
        print("\n❌ Detection failed to start.")
        print("💡 Troubleshooting tips:")
        print("   - Try different camera indices (0, 1, 2)")
        print("   - Check if camera is being used by another application")
        print("   - Ensure camera drivers are installed")
        print("   - Try running as administrator")


if __name__ == "__main__":
    main()
