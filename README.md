# Go1 Gesture Control (MuJoCo + MediaPipe)

<img width="1920" height="1200" alt="Screenshot 2026-12-22 130114" src="https://github.com/user-attachments/assets/bf98a6d5-ac53-454a-b6dd-b30272da084d" />

Control a simulated Unitree Go1 robot dog with your hand through your webcam. Simulation only, no real robot needed.

## What it has
- Live webcam hand tracking (MediaPipe) and finger-count gestures
- MuJoCo physics simulation of the Go1: walk forward and back, sit, stand, jump
- Dashboard with webcam view, robot status and buttons
- Keyboard mode if you have no webcam

## Prerequisites
- **Python 3.9 to 3.12** recommended: https://www.python.org/downloads/ (on Windows, tick "Add python.exe to PATH")
- **Webcam** (optional with keyboard mode)
- **Internet** for the first setup
- **MuJoCo**: installed by pip, no separate download or license key needed (https://mujoco.org)
- Python packages: `mujoco`, `mediapipe`, `opencv-python`, `numpy`

## How to run

### Windows (easiest)
1. Extract the ZIP.
2. Double-click `START.bat`. It installs anything missing, then starts the app.

### Manual (Windows, macOS, Linux)
Open a terminal inside the `go1-gesture-control` folder:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS / Linux)
pip install -r requirements.txt
python setup_check.py
python main.py
```

On macOS / Linux use `python3` if `python` is not found.

### Options
- `python main.py --keyboard` : W forward, S back, X sit/stand, J jump, F stop
- `python main.py --no-cam` : start with the camera off

## Gestures
| Gesture | Action |
|---|---|
| 1 finger (index) | walk backward |
| 2 fingers | sit (hold to stay sitting) |
| 3 fingers | jump (3 s cooldown, not while sitting) |
| 4 or 5 fingers | walk forward |
| Fist | stop / stand up |
| No hand | robot stops and holds posture |

## Controls
| Key | Action |
|---|---|
| Space | emergency stop on/off |
| P | pause / resume |
| R | reset |
| V | change camera view |
| W | webcam on/off |
| Q / Esc | quit |

Drag with the mouse to rotate the view, use the wheel to zoom.

## Folder structure
| File | Purpose |
|---|---|
| `main.py` | entry point |
| `START.bat` | Windows launcher |
| `setup_check.py` | checks and installs dependencies |
| `webcam.py`, `hand_tracking.py`, `gesture_recognition.py` | camera and gestures |
| `robot_controller.py`, `locomotion.py`, `jump_controller.py` | robot movement |
| `simulation.py` | MuJoCo scene |
| `dashboard.py` | on-screen UI |
| `config/` | settings (`config.json`) and scene file |
| `models/unitree_go1/` | Go1 robot model |
| `tests/` | tests that need no webcam |

## Tests
```
python tests/gesture_test.py
python tests/controller_test.py
python tests/jump_test.py
python tests/integration_test.py
```

## Troubleshooting
- **Camera not opening:** close Zoom/Teams, check camera permissions, or change `camera.index` in `config/config.json`.
- **Hand not detected:** use good light, keep the whole hand in frame, palm facing the camera.
- **Slow:** lower `sim.render_w` and `sim.render_h` in the config.
- **MediaPipe install fails:** use Python 3.11 or 3.12.

## Credits
The Go1 robot model is (c) Unitree Robotics, BSD-3-Clause, taken from google-deepmind/mujoco_menagerie. See `models/unitree_go1/LICENSE`.
