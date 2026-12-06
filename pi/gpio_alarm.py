"""Play an alarm beep pattern on the Pi 5 speaker."""

from contextlib import contextmanager
import sys
import threading

PIN = 18
FREQUENCY_HZ = 2000  # small speakers are loudest around 2 kHz
DUTY_PERCENT = 50  # a symmetric square wave gives the most volume
BEEPS = 8
ON_SECONDS = 0.4
OFF_SECONDS = 0.25  # 8 beeps last about 5 seconds


@contextmanager
def gpio_alarm():
    import lgpio

    chip = lgpio.gpiochip_open(0)
    stop = threading.Event()
    playing = threading.Lock()

    def play():
        try:
            for _ in range(BEEPS):
                lgpio.tx_pwm(chip, PIN, FREQUENCY_HZ, DUTY_PERCENT)
                if stop.wait(ON_SECONDS):
                    break
                lgpio.tx_pwm(chip, PIN, 0, 0)
                if stop.wait(OFF_SECONDS):
                    break
        except lgpio.error as error:
            print(f"GPIO alarm failed: {error}", file=sys.stderr, flush=True)
        finally:
            try:
                lgpio.tx_pwm(chip, PIN, 0, 0)
            except lgpio.error:
                pass
            playing.release()

    def beep():
        # Do not block the fusion loop; ignore a new alarm while one is sounding.
        if playing.acquire(blocking=False):
            threading.Thread(target=play, daemon=True).start()

    try:
        lgpio.gpio_claim_output(chip, PIN, 0)
        yield beep
    finally:
        stop.set()
        with playing:
            pass
        lgpio.gpiochip_close(chip)
