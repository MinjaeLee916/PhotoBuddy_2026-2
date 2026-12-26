"""PhotoBuddy hw_link — the only door from the Pi software to the ESP32 (role C).

    from hw_link import get_link, HwRefused, HwStopped, HwLinkLost
    hw = get_link()                      # PB_HW=fake (default) | real, one per process
    hw.claim("auto")                     # guest session starts: laptop driving refused
    hw.drive(40, 40, ms=500)             # PWM -80..80; ms=None: one 300 ms lease
    hw.set_height(150)                   # wheels off -> UNLOCK -> Z -> LOCK (~2-3.5 s)
    hw.pan_tilt(10, -5)                  # absolute degrees; waits for the servos
    hw.status()                          # never raises; dict for screens/logs
    hw.claim("manual")                   # session ends
    hw.stop()                            # EMERGENCY stop only; wheels only: drive(0, 0)

Laptop drive page:  app.include_router(hw_link.drive_page.make_router())
Bench CLI:          python -m hw_link --help
Guide:              docs/hw_link.md
"""
import logging

from .core import (HwError, HwLink, HwLinkLost, HwRefused, HwStopped, PIN_OUT_ACTION,
                   close_link, drive_signs, fake_link, get_link)

logging.getLogger("hw_link").addHandler(logging.NullHandler())   # the app decides where logs go

__version__ = "0.4.0"
FIRMWARE_BANNER = "READY_R21_4"

__all__ = ["HwError", "HwRefused", "HwStopped", "HwLinkLost", "HwLink", "PIN_OUT_ACTION",
           "get_link", "close_link", "fake_link", "drive_signs", "__version__", "FIRMWARE_BANNER"]
