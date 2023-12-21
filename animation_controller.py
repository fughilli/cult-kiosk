import threading
import time

try:
    import board
    import neopixel
    has_neopixel = True
except:
    has_neopixel = False

    class Pixels:

        def __init__(self, size):
            self.size = size

        def __setitem__(self, index, value):
            pass

        def show(self):
            pass


def no_animation(num_leds, t):
    return [(0, 0, 0)] * num_leds


def blue_chaser_animation(num_leds, t):
    colors = [(0, 0, 0) for _ in range(num_leds)]  # Initialize all LEDs to off
    head_position = int(
        t * 3) % num_leds  # Calculate the position of the chaser head

    for i in range(num_leds):
        distance = (i - head_position + num_leds) % num_leds

        # Tail should only be behind the head
        if 0 < distance:
            # Calculate intensity with a decay effect for the tail
            intensity = max(0, 255 -
                            (distance * 80))  # Adjust decay rate as needed
            colors[i] = (0, 0, intensity)
        elif distance == 0:
            # Maximum intensity for the head
            colors[i] = (0, 0, 255)

    return colors


def red_chaser_animation_fast(num_leds, t):
    colors = [(0, 0, 0) for _ in range(num_leds)]  # Initialize all LEDs to off
    head_position = int(
        t * 6) % num_leds  # Calculate the position of the chaser head

    for i in range(num_leds):
        distance = (i - head_position + num_leds) % num_leds

        # Tail should only be behind the head
        if 0 < distance:
            # Calculate intensity with a decay effect for the tail
            intensity = max(0, 255 -
                            (distance * 80))  # Adjust decay rate as needed
            colors[i] = (intensity, 0, 0)
        elif distance == 0:
            # Maximum intensity for the head
            colors[i] = (255, 0, 0)

    return colors


# Sample animation function
def rainbow_animation(num_leds, t):
    return [(int((i * 256 / num_leds) + t) % 256, 0, 0)
            for i in range(num_leds)]


# AnimationController class
class AnimationController:

    def __init__(self, num_leds, pixels):
        self.num_leds = num_leds
        self.animations = [
            no_animation, blue_chaser_animation, red_chaser_animation_fast
        ]
        self.current_animation = 0
        self.running = True
        self.pixels = pixels
        self.thread = threading.Thread(target=self.run)
        self.thread.start()

    def set_animation(self, animation_index):
        if 0 <= animation_index < len(self.animations):
            self.current_animation = animation_index

    def run(self):
        while self.running:
            t = time.time()
            colors = self.animations[self.current_animation](self.num_leds, t)
            for i in range(self.num_leds):
                self.pixels[i] = colors[i]
            self.pixels.show()
            time.sleep(0.02)

    def stop(self):
        self.running = False
        self.thread.join()


def get_animation_controller():
    if has_neopixel:
        pixels = neopixel.NeoPixel(board.D18,
                                   12,
                                   brightness=1,
                                   auto_write=False,
                                   pixel_order=neopixel.GRB)
    else:
        pixels = Pixels(12)
    return AnimationController(12, pixels)
