#dev/creator=tubakhxn
import importlib
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(ROOT, "models", "unitree_go1")
RAW = "https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/unitree_go1/"
MODEL_FILES = ["go1.xml", "LICENSE", "assets/trunk.stl", "assets/hip.stl", "assets/thigh.stl",
               "assets/thigh_mirror.stl", "assets/calf.stl"]
TASK_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
TASK_PATH = os.path.join(ROOT, "models", "hand_landmarker.task")
PKGS = [("numpy", "numpy"), ("cv2", "opencv-python"), ("mujoco", "mujoco"), ("mediapipe", "mediapipe")]


def has(mod):
    try:
        importlib.invalidate_caches()
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def import_works(mod):
    return subprocess.call([sys.executable, "-c", f"import {mod}"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL) == 0


def pip(*args):
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"]
    if subprocess.call(cmd + list(args)) == 0:
        return True
    print("[..] retrying with --user")
    return subprocess.call(cmd + ["--user", *args]) == 0


def install_mediapipe():
    if sys.version_info < (3, 13) and not os.environ.get("SETUP_FORCE_NEW"):
        if pip("mediapipe>=0.10.14,<0.10.22"):
            return True
        print("[..] older MediaPipe unavailable for this Python, using the newer Tasks API build")
    if has("cv2"):
        if pip("--no-deps", "mediapipe") and pip("absl-py", "flatbuffers", "sounddevice", "matplotlib", "certifi", "numpy"):
            return True
    return pip("mediapipe")


def ensure_packages(install):
    ok = True
    for mod, pkg in PKGS:
        if has(mod):
            print(f"[ok] {mod} already installed")
            continue
        print(f"[..] {mod} missing")
        if not install:
            ok = False
            continue
        done = install_mediapipe() if mod == "mediapipe" else pip(pkg)
        done = done and import_works(mod)
        print(f"[{'ok' if done else 'FAIL'}] install {pkg}")
        ok &= done
    return ok


def download(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        f.write(r.read())


def ensure_model():
    for f in MODEL_FILES:
        p = os.path.join(MODEL_DIR, *f.split("/"))
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            continue
        print(f"[..] downloading Go1 model file {f}")
        try:
            download(RAW + f, p)
        except Exception as e:
            print(f"[FAIL] could not download {f}: {e}")
            return False
    scene = os.path.join(MODEL_DIR, "scene_gesture.xml")
    src = os.path.join(ROOT, "config", "scene_gesture.xml")
    if not os.path.isfile(scene) and os.path.isfile(src):
        with open(src, "rb") as a, open(scene, "wb") as b:
            b.write(a.read())
    print("[ok] Go1 model files present")
    return True


def ensure_task_model():
    legacy = subprocess.call([sys.executable, "-c", "import mediapipe as mp; assert hasattr(mp.solutions.hands, 'Hands')"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
    if legacy:
        return True
    if os.path.isfile(TASK_PATH) and os.path.getsize(TASK_PATH) > 1000:
        return True
    print("[..] downloading MediaPipe hand_landmarker.task")
    try:
        download(TASK_URL, TASK_PATH)
        return True
    except Exception as e:
        print(f"[FAIL] hand model download: {e}")
        return False


def verify_model():
    import mujoco
    m = mujoco.MjModel.from_xml_path(os.path.join(MODEL_DIR, "scene_gesture.xml"))
    assert m.nu == 12, "unexpected actuator count"
    print(f"[ok] Go1 model loads ({m.nbody} bodies, {m.nu} actuators)")


def main():
    install = "--install" in sys.argv
    print(f"Python {sys.version.split()[0]}  ({sys.executable})")
    if sys.version_info < (3, 9):
        print("[FAIL] Python 3.9+ required")
        return 1
    ok = ensure_packages(install)
    ok = ok and ensure_model()
    ok = ok and ensure_task_model()
    if ok:
        try:
            verify_model()
        except Exception as e:
            print("[FAIL] model verify:", e)
            ok = False
    print("SETUP OK" if ok else "SETUP FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
