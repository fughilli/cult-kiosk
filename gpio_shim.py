has_gpio = False
try:
    import RPi.GPIO as GPIO
    has_gpio = True
except:
    pass

if not has_gpio:
    class GPIO:
        @classmethod
        def setup(self, *args):
            pass
        @classmethod
        def add_event_detect(self, *args, **kwargs):
            pass
        @classmethod
        def input(self, pin):
            return False
        @classmethod
        def setmode(self, mode):
            pass
        @classmethod
        def output(self, pin, level):
            pass
        @classmethod
        def cleanup(self):
            pass

        BOTH = 0
        IN = 1
        OUT = 2
        BCM = 3
