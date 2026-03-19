import subprocess
import io
import cv2
import numpy as np
from PIL import Image

DEVICE = "127.0.0.1:5555"
DISPLAY_HEIGHT = 900

STEPS = [
    "ATTACK pos 0: click Damage, Attack Speed, Crit Chance, Crit Factor, Range, Damage/Meter",
    "ATTACK pos 1: scroll to middle — click Multishot Chance, Multishot Targets + visible rows",
    "ATTACK pos 2: scroll to bottom — click Rapid Fire Chance, Rapid Fire Duration, Bounce Shot Chance, Bounce Shot Targets, Bounce Shot Range",
    "DEFENCE pos 0: click Health, Defense%, Defense Absolute, Thorn Damage, Lifesteal",
    "DEFENCE pos 1: scroll down — click Knockback Chance, Knockback Force, Orb Speed, Orbs",
    "UTILITIES pos 0: click Cash Bonus, Coins/Kill Bonus, Free Attack Upgrade, Free Defense Upgrade",
    "UTILITIES pos 1: scroll down — click Free Utility Upgrade",
]

def take_screenshot():
    result = subprocess.run(
        ["adb", "-s", DEVICE, "exec-out", "screencap", "-p"],
        capture_output=True
    )
    return Image.open(io.BytesIO(result.stdout))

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

# Show blank start screen
blank = np.zeros((DISPLAY_HEIGHT, int(DISPLAY_HEIGHT * 0.56), 3), dtype=np.uint8)
cv2.putText(blank, "Press SPACE to start", (20, DISPLAY_HEIGHT//2),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
cv2.imshow(win_name, blank)
cv2.waitKey(0)

for step_idx, step_label in enumerate(STEPS):
    clicks = []
    print(f"\nStep {step_idx+1}/{len(STEPS)}: {step_label}", flush=True)
    print("Set BlueStacks to this position, then press SPACE to capture. Click buttons. Press Q when done.", flush=True)

    # Wait for SPACE to capture screenshot
    while True:
        # Show instructions on blank screen
        inst = np.zeros((DISPLAY_HEIGHT, int(DISPLAY_HEIGHT * 0.56), 3), dtype=np.uint8)
        lines = [
            f"Step {step_idx+1}/{len(STEPS)}",
            "",
        ] + [step_label[i:i+35] for i in range(0, len(step_label), 35)] + [
            "",
            "Set BlueStacks to position,",
            "then press SPACE to capture.",
        ]
        for i, line in enumerate(lines):
            cv2.putText(inst, line, (15, 60 + i*30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
        cv2.imshow(win_name, inst)
        key = cv2.waitKey(100) & 0xFF
        if key == ord(' '):
            break

    # Capture and display screenshot
    img = take_screenshot()
    orig_w, orig_h = img.size
    scale = DISPLAY_HEIGHT / orig_h
    display_w = int(orig_w * scale)

    img_display = np.array(img.resize((display_w, DISPLAY_HEIGHT)))
    img_display = cv2.cvtColor(img_display, cv2.COLOR_RGB2BGR)

    # Draw step label on image
    cv2.putText(img_display, f"Step {step_idx+1}: click buttons, press Q when done",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,255,255), 1)
    cv2.imshow(win_name, img_display)

    # Wait for Q to finish this step
    while True:
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    all_results[step_idx] = {"label": step_label, "clicks": list(clicks)}
    print(f"  Saved {len(clicks)} clicks.", flush=True)

cv2.destroyAllWindows()

print("\n" + "="*60, flush=True)
print("CALIBRATION COMPLETE\n", flush=True)
for idx, data in all_results.items():
    print(f"Step {idx+1}: {data['label']}", flush=True)
    print(f"  {data['clicks']}", flush=True)
