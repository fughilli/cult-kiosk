import threading
import time
import logging

from gpio_shim import GPIO

# Configure logging
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s - %(levelname)s - %(message)s')


class MultiSensor:

    def __init__(self,
                 gpio_pins,
                 mutual_duration_sec,
                 trigger_mode=GPIO.BOTH,
                 pull_up_down=None):
        logging.debug(
            "Initializing MultiSensor with pins: %s, mutual duration: %s",
            gpio_pins, mutual_duration_sec)
        self.gpio_pins = gpio_pins
        self.mutual_duration_sec = mutual_duration_sec
        self.trigger_mode = trigger_mode
        self.pull_up_down = pull_up_down
        self.handlers = []
        self.pin_states = {pin: False for pin in gpio_pins}
        self.start_time = None
        self.lock = threading.Lock()
        self.active_timer = None

        for pin in gpio_pins:
            if pull_up_down is not None:
                GPIO.setup(pin, GPIO.IN, pull_up_down)
            else:
                GPIO.setup(pin, GPIO.IN)
            logging.debug("Setup GPIO pin %s with trigger mode %s", pin,
                          trigger_mode)
            GPIO.add_event_detect(pin,
                                  trigger_mode,
                                  callback=self._pin_callback,
                                  bouncetime=500)

    def _pin_callback(self, pin):
        logging.debug("Pin callback triggered for pin: %s", pin)
        with self.lock:
            self.pin_states[pin] = GPIO.input(pin)
            logging.debug("Pin states updated: %s", self.pin_states)

            if all(self.pin_states.values()):
                if self.start_time is None:
                    self.start_time = time.time()
                logging.debug("All pins are asserted. Starting timer.")
                self._start_timer()
            else:
                self.start_time = None
                logging.debug("Not all pins are asserted. Canceling timer.")
                self._cancel_timer()

    def _start_timer(self):
        if self.active_timer is not None:
            logging.debug(
                "Canceling existing timer before starting a new one.")
            self.active_timer.cancel()

        self.active_timer = threading.Timer(self.mutual_duration_sec,
                                            self._fire)
        self.active_timer.start()
        logging.debug("Timer started with duration %s seconds",
                      self.mutual_duration_sec)

    def _cancel_timer(self):
        if self.active_timer is not None:
            self.active_timer.cancel()
            logging.debug("Active timer canceled.")
            self.active_timer = None

    def _refresh(self):
        """Re-read the pins. Edge callbacks are debounced (bouncetime), so a
        quick release can be missed and pin_states would stay 'pressed'."""
        for pin in self.gpio_pins:
            self.pin_states[pin] = GPIO.input(pin)
        if not all(self.pin_states.values()):
            self.start_time = None
            self._cancel_timer()

    def _fire(self):
        with self.lock:
            self._refresh()
            if all(self.pin_states.values()):
                logging.debug(
                    "Timer expired and all pins are still asserted. Firing handlers."
                )
                for handler in self.handlers:
                    threading.Thread(target=handler).start()
                self.start_time = None
            else:
                logging.debug(
                    "Timer expired but not all pins are asserted. Not firing handlers."
                )

    def register(self, handler):
        logging.debug("Handler registered.")
        self.handlers.append(handler)

    def touching(self):
        """True while every sensor pin is asserted (a thumb is on the scanner)."""
        with self.lock:
            self._refresh()
            return all(self.pin_states.values())

    def progress(self):
        with self.lock:
            self._refresh()
            if self.start_time is None or not all(self.pin_states.values()):
                return 0.0
            elapsed_time = time.time() - self.start_time
            progress = elapsed_time / self.mutual_duration_sec
            return min(1.0, progress)  # Ensure progress does not exceed 1.0
