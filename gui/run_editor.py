#!/usr/bin/env python3
"""Launch the XCOM Save Editor GUI from a source checkout or a frozen build."""
import os
import sys
import tempfile
import traceback


def _crash_log(text: str):
    try:
        path = os.path.join(tempfile.gettempdir(), "xcom_save_editor_crash.log")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except Exception:
        pass


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    _crash_log("--- start ---")
    try:
        from xcom_editor.app import main as run
        run()
        _crash_log("--- mainloop returned ---")
    except BaseException:
        _crash_log(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
