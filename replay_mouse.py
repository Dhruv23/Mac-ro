#!/usr/bin/env python3
"""
replay_mouse.py
Replay a recorded mouse macro JSON file in a loop until ESC is pressed.
Usage:
  python replay_mouse.py             # uses mouse_macro.json
  python replay_mouse.py --in file.json --loops 0
Options:
  --in/-i    input JSON file (default mouse_macro.json)
  --delay    extra delay between loops in seconds (default 0)
  --speed    speed multiplier (0.5 = half speed, 2.0 = double speed). Default 1.0
  --stop-key choose stop key name (default ESC). Only ESC is implemented for simplicity.
"""
import argparse
import json
import time
import threading
from pathlib import Path
from pynput import mouse, keyboard
from pynput.mouse import Controller as MouseController, Button

def load_macro(path):
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"{path} not found.")
    with p.open("r", encoding="utf-8") as f:
        payload = json.load(f)
    events = payload.get("events", [])
    # sort by time (just in case)
    events.sort(key=lambda e: e["t"])
    return events

def perform_events_once(mouse_ctrl, events, speed=1.0):
    if not events:
        return
    prev_t = 0.0
    for e in events:
        # wait the delta adjusted by speed
        dt = (e["t"] - prev_t) / float(speed)
        if dt > 0:
            time.sleep(dt)
        prev_t = e["t"]
        typ = e["type"]
        if typ == "move":
            x, y = e["pos"]
            try:
                mouse_ctrl.position = (x, y)
            except Exception:
                # fallback to move
                mouse_ctrl.move(x, y)
        elif typ == "click":
            x, y = e["pos"]
            btn_name = e.get("button", "left")
            count = 1
            btn = Button.left if "left" in btn_name else Button.right if "right" in btn_name else Button.middle
            pressed = e.get("pressed", True)
            # For click events we simulate press+release at the appropriate times.
            # Many recorders record both pressed and released events; to be robust, use pressed=true -> press, pressed=false -> release
            if pressed:
                mouse_ctrl.position = (x, y)
                mouse_ctrl.press(btn)
            else:
                mouse_ctrl.position = (x, y)
                mouse_ctrl.release(btn)
        elif typ == "scroll":
            dx = e.get("dx", 0)
            dy = e.get("dy", 0)
            # move to the recorded pos first (optional)
            pos = e.get("pos")
            if pos:
                try:
                    mouse_ctrl.position = tuple(pos)
                except Exception:
                    pass
            mouse_ctrl.scroll(dx, dy)
        else:
            # unknown event type - ignore
            pass

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", "-i", dest="infile", default="mouse_macro.json", help="Input JSON file")
    p.add_argument("--delay", type=float, default=0.0, help="Extra delay between loops (seconds)")
    p.add_argument("--speed", type=float, default=1.0, help="Playback speed multiplier (1.0 = normal)")
    args = p.parse_args()

    events = load_macro(args.infile)
    if not events:
        print("No events found in the macro.")
        return

    mouse_ctrl = MouseController()
    stop_event = threading.Event()

    def on_press(key):
        try:
            if key == keyboard.Key.esc:
                print("\nESC pressed — stopping replay.")
                stop_event.set()
                return False
        except Exception:
            pass

    kb_listener = keyboard.Listener(on_press=on_press)
    kb_listener.start()

    print(f"Starting replay of {len(events)} events from {args.infile}. Press ESC to stop.")
    try:
        while not stop_event.is_set():
            perform_events_once(mouse_ctrl, events, speed=args.speed)
            # small pause between loops; allow stop_event to be set during this sleep
            for _ in range(int(max(1, args.delay*10))):
                if stop_event.is_set():
                    break
                time.sleep(0.1)
            # if delay is fractional remainder
            rem = args.delay - int(args.delay)
            if rem > 0 and not stop_event.is_set():
                time.sleep(rem)
    except KeyboardInterrupt:
        print("KeyboardInterrupt — stopping.")
    finally:
        stop_event.set()
        kb_listener.stop()
        kb_listener.join()
        print("Replay stopped.")

if __name__ == "__main__":
    main()
