"""Play one short, low-duty-cycle tone on the Pi 5 speaker."""

from contextlib import contextmanager
import sys


@contextmanager
def gpio_alarm():
    import lgpio

    pin = 18
    chip = lgpio.gpiochip_open(0)
    try:
        lgpio.gpio_claim_output(chip, pin, 0)

        def beep():
            try:
                # 100 cycles at 660 Hz last about 150 ms.
                lgpio.tx_pwm(chip, pin, 660, 3, 0, 100)
            except lgpio.error as error:
                print(f"GPIO alarm failed: {error}", file=sys.stderr, flush=True)

        yield beep
    finally:
        lgpio.gpiochip_close(chip)
