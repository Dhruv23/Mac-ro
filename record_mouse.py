#!/usr/bin/env python3
"""
record_mouse.py
Record mouse events (move, click, scroll) with timestamps.
Usage:
  python record_mouse.py            # press ESC to stop, saves mouse_macro.json
  python record_mouse.py --out file.json
  python record_mouse.py --duration 10   # record for 10 seconds then stop
"""
import argparse
import json
import time
import threading
from pathlib import Path
from pynput import mouse, keyboard
from pynput.mouse import Button

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", "-o", default="mouse_macro.json", help="Output JSON file")
    p.add_argument("--duration", "-d", type=float, default=None,
                   help="Record duration in seconds (optional). If omitted, press ESC to stop.")
    args = p.parse_args()

    events = []
    start_time = time.time()
    stop_event = threading.Event()

    def stamp():
        return time.time() - start_time

    # Mouse callbacks
    def on_move(x, y):
        events.append({"t": round(stamp(), 6), "type": "move", "pos": [int(x), int(y)]})

    def on_click(x, y, button, pressed):
        events.append({
            "t": round(stamp(), 6),
            "type": "click",
            "pos": [int(x), int(y)],
            "button": str(button.name if hasattr(button, "name") else button),
            "pressed": bool(pressed)
        })

    def on_scroll(x, y, dx, dy):
        events.append({"t": round(stamp(), 6), "type": "scroll", "pos": [int(x), int(y)], "dx": dx, "dy": dy})

    # Keyboard callback to stop (Esc)
    def on_key_press(key):
        try:
            if key == keyboard.Key.esc:
                print("\nESC pressed — stopping recording.")
                stop_event.set()
                # stop the keyboard listener by returning False
                return False
        except Exception:
            pass

    mouse_listener = mouse.Listener(on_move=on_move, on_click=on_click, on_scroll=on_scroll)
    kb_listener = keyboard.Listener(on_press=on_key_press)

    print("Starting mouse recording.")
    if args.duration:
        print(f"Will record for {args.duration} seconds (or press ESC to stop earlier).")
    else:
        print("Press ESC to stop recording.")

    mouse_listener.start()
    kb_listener.start()

    if args.duration:
        # Wait for duration or until ESC triggers stop_event
        stop_event.wait(timeout=args.duration)
        if not stop_event.is_set():
            print(f"\nDuration {args.duration}s reached — stopping recording.")
            stop_event.set()
    else:
        # Wait until ESC pressed
        stop_event.wait()

    # stop listeners
    mouse_listener.stop()
    # keyboard listener already stops when returning False; ensure join
    kb_listener.stop()
    kb_listener.join()
    mouse_listener.join()

    # Write events to file
    out_path = Path(args.out)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump({"meta": {"recorded_at": time.time(), "duration": (time.time()-start_time)},
                   "events": events}, f, indent=2)
    print(f"Saved {len(events)} events to {out_path.resolve()}")

if __name__ == "__main__":
    main()
