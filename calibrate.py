import subprocess
import io
import time
import cv2
import numpy as np
from PIL import Image

DEVICE = "127.0.0.1:5555"
DISPLAY_HEIGHT = 900

STEPS = [
    "UTILITIES pos 0 (top): Cash Bonus, Coins/Kill Bonus, Free Attack Upgrade, Free Defense Upgrade",
    "UTILITIES pos 1 (bottom): Free Utility Upgrade, Recovery Amount, Max Recovery, Package Chance",
]

def take_screenshot():
    result = subprocess.run(
        ["adb", "-s", DEVICE, "exec-out", "screencap", "-p"],
        capture_output=True
    )
    return Image.open(io.BytesIO(result.stdout))

def swipe(x1, y1, x2, y2, duration_ms=400):
    subprocess.run([
        "adb", "-s", DEVICE, "shell", "input", "swipe",
        str(x1), str(y1), str(x2), str(y2), str(duration_ms)
    ])

def scroll_to_top():
    swipe(524, 1700, 524, 2800, 100)
    time.sleep(0.2)

def scroll_to_bottom():
    swipe(524, 2335, 524, 1500, 100)
    time.sleep(0.5)

SCROLL_FNS = [scroll_to_top, scroll_to_bottom]

all_results = {}
clicks = []
img_display = None
scale = 1.0

def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        real_x = int(x / scale)
        real_y = int(y / scale)
        clicks.append((real_x, real_y))
        print(f"  Click {len(clicks)}: ({real_x}, {real_y})", flush=True)
        cv2.circle(img_display, (x, y), 6, (0, 255, 0), -1)
        cv2.putText(img_display, str(len(clicks)), (x+7, y-7),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        cv2.imshow(win_name, img_display)

win_name = "Calibrate"
cv2.namedWindow(win_name)
cv2.setMouseCallback(win_name, on_click)

# Start screen
blank = np.zeros((DISPLAY_HEIGHT, int(DISPLAY_HEIGHT * 0.56), 3), dtype=np.uint8)
cv2.putText(blank, "Make sure you are on the", (20, DISPLAY_HEIGHT//2 - 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
cv2.putText(blank, "UTILITIES tab, then press SPACE.", (20, DISPLAY_HEIGHT//2 + 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
cv2.imshow(win_name, blank)
cv2.waitKey(0)

for step_idx, step_label in enumerate(STEPS):
    clicks = []
    print(f"\nStep {step_idx+1}/{len(STEPS)}: {step_label}", flush=True)

    # Scroll to the right position
    print("  Scrolling...", flush=True)
    SCROLL_FNS[step_idx]()

    # Capture screenshot
    img = take_screenshot()
    orig_w, orig_h = img.size
    scale = DISPLAY_HEIGHT / orig_h
    display_w = int(orig_w * scale)

    img_display = np.array(img.resize((display_w, DISPLAY_HEIGHT)))
    img_display = cv2.cvtColor(img_display, cv2.COLOR_RGB2BGR)

    cv2.putText(img_display, f"Step {step_idx+1}: click buttons, press Q when done",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    cv2.imshow(win_name, img_display)
    print("  Click the buttons you want to buy. Press Q when done.", flush=True)

    while True:
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    all_results[step_idx] = {"label": step_label, "clicks": list(clicks)}
    print(f"  Saved {len(clicks)} clicks.", flush=True)
    time.sleep(0.5)

cv2.destroyAllWindows()

print("\n" + "="*60, flush=True)
print("CALIBRATION COMPLETE\n", flush=True)
for idx, data in all_results.items():
    print(f"Step {idx+1}: {data['label']}", flush=True)
    print(f"  {data['clicks']}", flush=True)
