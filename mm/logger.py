# logger.py — Session Logging & Analytics
#
# Records every gesture and voice command with timestamps.
# Saves to logs/session_YYYYMMDD_HHMMSS.json
# Generates a usage report: most-used gestures, commands per minute, etc.

import json
import os
import time
from collections import Counter
from datetime import datetime


LOGS_DIR = "logs"


class SessionLogger:
    def __init__(self):
        os.makedirs(LOGS_DIR, exist_ok=True)
        self.session_id  = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_path    = os.path.join(LOGS_DIR, f"session_{self.session_id}.json")
        self.start_time  = time.time()
        self.events      = []          # list of event dicts
        self._last_event = {}          # deduplicate rapid repeats
        print(f"[Logger] Session: {self.session_id}")

    # ── Logging ───────────────────────────────────────────────────────────────

    def log_gesture(self, gesture: str):
        if gesture and gesture != self._last_event.get("gesture"):
            self._record("gesture", gesture)
            self._last_event["gesture"] = gesture

    def log_voice(self, text: str, matched_fn: str = None):
        self._record("voice", text, extra={"fn": matched_fn})

    def log_profile_switch(self, profile: str):
        self._record("profile", profile)

    def log_error(self, msg: str):
        self._record("error", msg)

    def _record(self, kind: str, value: str, extra: dict = None):
        event = {
            "t":     round(time.time() - self.start_time, 2),
            "kind":  kind,
            "value": value,
        }
        if extra:
            event.update(extra)
        self.events.append(event)
        # Auto-save every 50 events
        if len(self.events) % 50 == 0:
            self.save()

    # ── Save / Load ───────────────────────────────────────────────────────────

    def save(self):
        data = {
            "session_id":    self.session_id,
            "start_time":    datetime.fromtimestamp(self.start_time).isoformat(),
            "duration_secs": round(time.time() - self.start_time),
            "event_count":   len(self.events),
            "events":        self.events,
        }
        with open(self.log_path, "w") as f:
            json.dump(data, f, indent=2)

    # ── Analytics ─────────────────────────────────────────────────────────────

    def report(self) -> str:
        if not self.events:
            return "No events recorded yet."

        duration   = time.time() - self.start_time
        gestures   = [e["value"] for e in self.events if e["kind"] == "gesture"]
        voice_cmds = [e["value"] for e in self.events if e["kind"] == "voice"]
        errors     = [e["value"] for e in self.events if e["kind"] == "error"]

        g_counter  = Counter(gestures)
        v_counter  = Counter(voice_cmds)

        lines = [
            f"═══ Session Report ═══════════════",
            f"  Session ID   : {self.session_id}",
            f"  Duration     : {int(duration//60)}m {int(duration%60)}s",
            f"  Total events : {len(self.events)}",
            f"  Gestures     : {len(gestures)} ({len(gestures)/max(duration/60,1):.1f}/min)",
            f"  Voice cmds   : {len(voice_cmds)}",
            f"  Errors       : {len(errors)}",
            "",
            "  Top gestures:",
        ]
        for gesture, count in g_counter.most_common(5):
            lines.append(f"    {gesture:<20} × {count}")

        if voice_cmds:
            lines.append("\n  Top voice commands:")
            for cmd, count in v_counter.most_common(5):
                lines.append(f"    {cmd[:30]:<30} × {count}")

        lines.append("══════════════════════════════════")
        report = "\n".join(lines)
        print(report)
        return report

    def close(self):
        self.save()
        self.report()
        print(f"[Logger] Session saved → {self.log_path}")
