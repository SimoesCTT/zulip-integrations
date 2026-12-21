"""tesseract bot for zulip_botserver (zulip_bots style).

Run with the Zulip botserver, e.g.:
    zulip-botserver --config-file <bot zuliprc> --bot-name tesseract
with this repository on PYTHONPATH, or use the stdlib outgoing-webhook
server instead: python3 -m simoesctt_zulip.server
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simoesctt_zulip.handlers import TesseractHandler  # noqa: E402

handler_class = TesseractHandler
