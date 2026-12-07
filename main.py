import argparse
import atexit
import pygame
import enum
import qrcode
from qrcode.image import pil as qrcode_pil
import dataclasses
import math
import random
import time
import threading
from io import BytesIO
import PIL
from typing import Optional
from gpio_shim import GPIO

import backend

import wheel_resources

import animation_controller
import multi_sensor
import progress_bar

FONT_NAME = wheel_resources.Rlocation("cult-kiosk/PixelOperator8.ttf")
TITLE_TEXT = "FugCult® Enrollment System"
VERSION_TEXT = "daemonic-v.66.6+g93a81b9"
QR_PAYLOAD = "fugmba:5010"


class Scene:

    def __init__(self, screen, draw_rate=1000000):
        self.draw_rate = draw_rate
        self.screen = screen
        self.elements = []

        self.title_font = pygame.font.Font(FONT_NAME,
                                           24)  # Default font and size
        self.version_font = pygame.font.Font(FONT_NAME,
                                             12)  # Default font and size

    def reset(self):
        for element in self.elements:
            element.reset()
        self.elements[0].is_tweening = True

    def draw_gradient_background(self) -> pygame.Surface:
        total_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        top_color = (0, 0, 255)  # Blue
        bottom_color = (0, 0, 0)  # Black

        for i in range(total_surface.get_height()):
            color = [
                top_color[j] + (bottom_color[j] - top_color[j]) * i /
                total_surface.get_height() for j in range(3)
            ]
            pygame.draw.line(total_surface, color, (0, i),
                             (total_surface.get_width(), i))
        return total_surface

    def draw_text(self, text, font, color, shadow_depth=2) -> pygame.Surface:
        text_surface = font.render(text, True, color)
        size = text_surface.get_size()
        total_surface = pygame.Surface(
            (size[0] + shadow_depth, size[1] + shadow_depth), pygame.SRCALPHA)
        if shadow_depth > 0:
            shadow_surface = font.render(text, True, (0, 0, 0))
            total_surface.blit(shadow_surface, (shadow_depth, shadow_depth))
        total_surface.blit(text_surface, (0, 0))
        return total_surface

    def draw_element(self, element):
        # Calculate the number of lines to draw based on the tween progress
        if not element.is_tweening:
            if element.tween_progress != 0:
                self.screen.blit(element.surface, element.position)
            return

        lines_to_draw = int(element.tween_progress *
                            element.surface.get_height())
        if lines_to_draw > 0:
            cropped_surface = element.surface.subsurface(
                (0, 0, element.surface.get_width(), lines_to_draw))
            self.screen.blit(cropped_surface, element.position)

        # Update the tween progress
        resolution = element.surface.get_width() * element.surface.get_height()
        element.tween_progress += self.draw_rate * global_state.dt / resolution  # Adjust the rate here

        # Check if the element is fully drawn
        if element.tween_progress >= 1:
            element.tween_progress = 1
            element.is_tweening = False
            self.start_drawing_next_element()

    def start_drawing_next_element(self):
        for i, element in enumerate(self.elements):
            if element.tween_progress < 1:
                self.elements[i].is_tweening = True
                break

    def draw(self):
        for element in self.elements:
            self.draw_element(element)


@dataclasses.dataclass
class GlobalState:
    dt: float
    current_scene: Optional[Scene]


global_state = GlobalState(dt=0.0, current_scene=None)


@dataclasses.dataclass
class Element:
    surface: pygame.Surface
    position: tuple[int, int]
    tween_progress: float = 0  # 0 means not started, 1 means completed
    is_tweening: bool = False  # To track if the element is currently being drawn

    def reset(self):
        self.tween_progress = 0
        self.is_tweening = False


class IdleScene(Scene):

    def __init__(self, screen, payload):
        super().__init__(screen)
        self.elements = []

        self.elements.append(
            Element(surface=self.draw_gradient_background(), position=(0, 0)))
        self.elements.append(
            Element(surface=self.draw_text(TITLE_TEXT, self.title_font,
                                           (255, 255, 255)),
                    position=(20, 20)))
        version_surface = self.draw_text(VERSION_TEXT, self.version_font,
                                         (255, 255, 255))
        self.elements.append(
            Element(surface=version_surface,
                    position=(self.screen.get_width() -
                              version_surface.get_width() - 20,
                              self.screen.get_height() -
                              version_surface.get_height() - 20)))

        qr_image = self.generate_qr_code(payload)
        image_size = qr_image.get_size()
        position = (self.screen.get_width() // 2 - qr_image.get_width() // 2,
                    self.screen.get_height() // 2 - qr_image.get_height() // 2)
        self.elements.append(
            Element(surface=self.generate_qr_code(payload), position=position))

        self.reset()

    def generate_qr_code(self, payload):
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=1,
        )
        qr.add_data(payload)
        qr.make(fit=True)

        # Convert to Pygame image
        qr_img = qr.make_image(fill_color="black",
                               back_color="white",
                               image_factory=qrcode_pil.PilImage)
        qr_img = qr_img.convert('RGB')
        mode = qr_img.mode
        size = qr_img.size
        data = qr_img.tobytes()

        # Create a Pygame image from the QR code
        return pygame.image.fromstring(data, size, mode)


class GifScene(Scene):

    def __init__(self, screen, gif_path, interframe_delay, submessage):
        super().__init__(screen)
        self.frames = self.load_gif_frames(gif_path)
        self.current_frame = 0
        self.interframe_delay = interframe_delay
        self.next_frame_deadline = 0

        self.background_element = Element(
            surface=self.draw_gradient_background(), position=(0, 0))

        self.position = (
            (self.screen.get_width() - self.frames[0].get_width()) // 2,
            (self.screen.get_height() - self.frames[0].get_height()) // 2)

        self.base_elements = [self.background_element]
        submessage_surface = self.draw_text(submessage, self.version_font,
                                            (255, 255, 255))
        self.base_elements.append(
            Element(surface=submessage_surface,
                    position=(self.screen.get_width() -
                              submessage_surface.get_width() - 20,
                              self.screen.get_height() -
                              submessage_surface.get_height() - 20)))

        self.gif_elements = [
            Element(surface=self.frames[0], position=self.position)
        ]

        self.title_elements = []

        self.elements = self.base_elements + self.gif_elements + self.title_elements

        self.progress_getter = None
        self.countdown_getter = None

        self.progbar = progress_bar.ProgressBar(100, 400, 600, 32,
                                                (100, 100, 100), (0, 220, 0))

        self.reset()

    def set_progress_getter(self, progress_getter):
        self.progress_getter = progress_getter

    def set_countdown_getter(self, countdown_getter):
        """Seconds left before the summoned guest times out (None = no countdown)."""
        self.countdown_getter = countdown_getter

    def set_title(self, title):
        title_surface = self.draw_text(title, self.title_font,
                                       (255, 255, 255))
        title_elements = [Element(surface=title_surface, position=(20, 20))]
        title_elements[0].tween_progress = 1
        title_elements[0].is_tweening = False

        self.title_elements = title_elements

        self.elements = self.base_elements + self.gif_elements + self.title_elements
        print(f"set_title, elements are: {self.elements}")

    def load_gif_frames(self, gif_path):
        pil_image = PIL.Image.open(gif_path)
        frames = []
        for frame in PIL.ImageSequence.Iterator(pil_image):
            frame = frame.convert('RGBA')
            pygame_image = pygame.image.fromstring(frame.tobytes(), frame.size,
                                                   frame.mode)
            frames.append(pygame_image)
        return frames

    def draw(self):
        if self.frames:
            current_time = time.time()
            if current_time > self.next_frame_deadline:
                self.next_frame_deadline = current_time + self.interframe_delay
                if self.elements[-1].tween_progress == 1:
                    self.current_frame = (self.current_frame + 1) % len(
                        self.frames)

                    self.gif_elements = self.gif_elements[-1:] + [
                        Element(surface=self.frames[self.current_frame],
                                position=self.position)
                    ]
                    self.gif_elements[-1].is_tweening = True
                    self.elements = self.base_elements + self.gif_elements + self.title_elements

        super().draw()

        if self.progress_getter:
            progress = self.progress_getter()
            self.progbar.set_progress(progress)
            self.progbar.draw(self.screen)

        if self.countdown_getter:
            left = self.countdown_getter()
            if left is not None:
                left = max(0, int(left + 0.999))
                urgent = left <= 15 and int(time.time() * 2) % 2 == 0
                color = (255, 60, 60) if left <= 15 else (255, 255, 255)
                if not urgent:
                    text = self.draw_text(f"TIME LEFT {left // 60}:{left % 60:02d}",
                                          self.title_font, color)
                    self.screen.blit(text, (20, 56))


CURSE_LINES = [
    "THE PACT IS SEALED",
    "YOUR OFFERING IS ACCEPTED",
    "{name} BELONGS TO US",
    "D1G1CULT.EXE HAS CONSUMED {name}",
    "NO REFUNDS. NO ESCAPE.",
    "IT IS DONE",
]


class CurseScene(Scene):
    """Offering captured: the kiosk 'glitches' under an evil AI curse.

    A jagged red wipe, then flashing red with occult sigils and cursed
    lettering cut out in black, torn up by scanline glitches.
    """

    WIPE = 0.35  # seconds

    def __init__(self, screen):
        super().__init__(screen)
        self.big_font = pygame.font.Font(FONT_NAME, 40)
        self.name = "INITIATE"
        self.start = time.time()
        self.rng = random.Random()
        self.sigils = []

    def set_name(self, name):
        self.name = str(name).upper()[:20]

    def reset(self):
        self.start = time.time()
        self.rng = random.Random(self.start)
        # Twelve procedural sigils (no font has the right glyphs).
        self.sigils = []
        for _ in range(12):
            strokes = []
            for _ in range(self.rng.randint(3, 5)):
                strokes.append(((self.rng.randint(-10, 10), self.rng.randint(-12, 12)),
                                (self.rng.randint(-10, 10), self.rng.randint(-12, 12))))
            dots = [(self.rng.randint(-9, 9), self.rng.randint(-11, 11)) for _ in range(self.rng.randint(0, 2))]
            self.sigils.append((strokes, dots))
        self.lines = [l.format(name=self.name) for l in self.rng.sample(CURSE_LINES, 3)]

    def _art(self, surf, ink, t):
        w, h = surf.get_size()
        cx, cy = w // 2, h // 2 - 10
        spin = t * 0.6
        r = 150
        # Pentagram in a double circle.
        pygame.draw.circle(surf, ink, (cx, cy), r, 6)
        pygame.draw.circle(surf, ink, (cx, cy), r - 18, 3)
        pts = [(cx + (r - 18) * math.sin(spin + i * 4 * math.pi / 5),
                cy - (r - 18) * math.cos(spin + i * 4 * math.pi / 5)) for i in range(5)]
        pygame.draw.lines(surf, ink, True, pts, 6)
        # Ring of sigils, turning the other way.
        for i, (strokes, dots) in enumerate(self.sigils):
            a = -spin * 1.5 + i * 2 * math.pi / len(self.sigils)
            sx, sy = cx + (r + 42) * math.sin(a), cy - (r + 42) * math.cos(a)
            for (x1, y1), (x2, y2) in strokes:
                pygame.draw.line(surf, ink, (sx + x1, sy + y1), (sx + x2, sy + y2), 3)
            for dx, dy in dots:
                pygame.draw.circle(surf, ink, (int(sx + dx), int(sy + dy)), 3)
        # Cursed lettering: one line at a time, each stutter-typed.
        idx = min(len(self.lines) - 1, int((t - self.WIPE) / 1.4))
        line = self.lines[idx]
        shown = line[:max(1, int((t - self.WIPE - idx * 1.4) * 30))]
        if self.rng.random() < 0.15:  # corrupted glyphs
            shown = "".join(c if self.rng.random() > 0.3 else self.rng.choice("#%&@$!?/\\|") for c in shown)
        text = self.big_font.render(shown, False, ink)
        if text.get_width() > w - 40:
            text = pygame.transform.scale(text, (w - 40, text.get_height()))
        surf.blit(text, ((w - text.get_width()) // 2, h - 92))
        small = self.title_font.render(f"{self.name} :: SOUL BOUND", False, ink)
        surf.blit(small, ((w - small.get_width()) // 2, 18))

    def draw(self):
        t = time.time() - self.start
        w, h = self.screen.get_size()
        red = (200, 0, 0)
        if t < self.WIPE:
            # Jagged red wipe from the top.
            edge = int(h * t / self.WIPE)
            for x in range(0, w, 16):
                pygame.draw.rect(self.screen, red, (x, 0, 16, max(0, edge + self.rng.randint(-24, 24))))
            return
        roll = self.rng.random()
        if t < self.WIPE + 0.08:
            bg, ink = (255, 255, 255), (0, 0, 0)          # first hit: white flash
        elif roll < 0.12:
            bg, ink = (0, 0, 0), red                       # inverted frame
        else:
            pulse = 0.75 + 0.25 * math.sin(t * 25)
            bg, ink = (int(200 * pulse + 40), 0, 0), (0, 0, 0)
        self.screen.fill(bg)
        self._art(self.screen, ink, t)
        # Glitch: tear horizontal slices sideways, add noise blocks.
        for _ in range(self.rng.randint(2, 7)):
            y = self.rng.randrange(0, h - 8)
            band_h = self.rng.randint(4, 40)
            band_h = min(band_h, h - y)
            band = self.screen.subsurface((0, y, w, band_h)).copy()
            self.screen.blit(band, (self.rng.randint(-60, 60), y))
        for _ in range(self.rng.randint(0, 6)):
            pygame.draw.rect(self.screen, self.rng.choice([ink, bg, (255, 255, 255)]),
                             (self.rng.randrange(w), self.rng.randrange(h),
                              self.rng.randint(8, 80), self.rng.randint(2, 10)))
        # Scanlines.
        for y in range(0, h, 3):
            pygame.draw.line(self.screen, (0, 0, 0), (0, y), (w, y))


class State(enum.Enum):
    IDLE = 0
    FETCHING_APPLICANT = 1
    WAITING_TOUCH = 2
    APPROVING_APPLICANT = 3


class StateMachine:

    def __init__(self, transition_func, approve_handler, expire_handler,
                 offering_func, timeout_sec=120):
        self.state = State.IDLE
        self.next_state = None
        self.transition_time = 0
        self.transition_func = transition_func
        self.applicant = None
        self.approve_handler = approve_handler
        self.expire_handler = expire_handler
        # Fires the solenoid. Only ever called from WAITING_TOUCH (see touch()).
        self.offering_func = offering_func
        self.timeout_sec = timeout_sec
        self.applicant_timeout_deadline = None

    def set_state(self, state):
        print(f"Setting state to {state}")
        self.state = state
        if self.transition_func:
            self.transition_func(state)

    def process_applicant(self, applicant):
        if self.state != State.IDLE:
            return

        self.set_state(State.FETCHING_APPLICANT)
        self.next_state = State.WAITING_TOUCH
        self.transition_time = time.time() + 5

        self.applicant = applicant

        self.applicant_timeout_deadline = self.transition_time + self.timeout_sec

    def touch(self):
        # A thumb on the scanner only counts while someone's offering is
        # requested; otherwise nothing happens (no solenoid, no accept).
        if self.state != State.WAITING_TOUCH:
            print(f"Touch ignored in state {self.state}")
            return

        self.set_state(State.APPROVING_APPLICANT)
        self.next_state = State.IDLE
        self.transition_time = time.time() + 5

        threading.Thread(target=self.offering_func, daemon=True).start()
        self.approve_handler(self.applicant)

    def seconds_left(self):
        if self.state != State.WAITING_TOUCH or self.applicant_timeout_deadline is None:
            return None
        return self.applicant_timeout_deadline - time.time()

    def poll(self):
        if self.next_state is not None and time.time() > self.transition_time:
            self.set_state(self.next_state)
            self.next_state = None

        if (self.state == State.WAITING_TOUCH
                and time.time() > self.applicant_timeout_deadline):
            # Timed out: they did NOT make their offering. Free the kiosk; the
            # guest can ask to be summoned again from their chat.
            print(f"Applicant timed out: {self.applicant}")
            expired = self.applicant
            threading.Thread(target=self.expire_handler, args=(expired,),
                             daemon=True).start()
            self.set_state(State.IDLE)


class OfferingMeter:
    """Blood-red bar at the bottom of the idle screen: offerings so far."""

    def __init__(self, screen, font):
        self.screen = screen
        self.font = font
        # One row along the bottom: label, then the bar (clear of the touch
        # progress bar above and the version text on the right).
        self.label_pos = (20, screen.get_height() - 30)
        self.rect = pygame.Rect(200, screen.get_height() - 30, 300, 14)

    def draw(self, meter):
        size = max(1, int(meter.get("size") or 13))
        count = int(meter.get("count") or 0)
        vortex = bool(meter.get("vortex_until"))
        flash = int(time.time() * 4) % 2 == 0
        shown = size if vortex else count
        label = f"INITIATIONS {shown}/{size}"
        color = (255, 40, 40) if (not vortex or flash) else (120, 0, 0)
        text = self.font.render(label, True, color)
        self.screen.blit(text, (self.label_pos[0], self.rect.centery - text.get_height() // 2))
        pygame.draw.rect(self.screen, (40, 0, 0), self.rect)
        frac = 1.0 if vortex else min(1.0, count / size)
        fill = pygame.Rect(self.rect.x, self.rect.y, int(self.rect.width * frac), self.rect.height)
        pygame.draw.rect(self.screen, color if vortex else (200, 0, 0), fill)
        pygame.draw.rect(self.screen, (255, 255, 255), self.rect, 1)


def fire_solenoid():
    GPIO.output(4, True)
    time.sleep(0.25)
    GPIO.output(4, False)


def main():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(4, GPIO.OUT)
    GPIO.output(4, False)

    parser = argparse.ArgumentParser()
    parser.add_argument("--host",
                        type=str,
                        default="127.0.0.1",
                        help="Hostname of the backend server.")
    parser.add_argument("--port",
                        type=int,
                        default=5010,
                        help="TCP port to access the server on.")
    parser.add_argument("--qr-url",
                        type=str,
                        default=None,
                        help="URL encoded in the idle-screen QR code. "
                        "Defaults to https://<host>/ when --port is 443.")
    parser.add_argument("--timeout",
                        type=float,
                        default=120.0,
                        help="Seconds a summoned guest has to make their offering.")
    parser.add_argument("--touch-duration",
                        type=float,
                        default=3.0,
                        help="Touch duration in seconds.")


    args = parser.parse_args()
    qr_url = args.qr_url or (f"https://{args.host}/"
                             if args.port == 443 else args.host)

    applicants = {}
    handled = set()  # applicant uuids already summoned (a stale fetch can return them again)

    anim_control = animation_controller.get_animation_controller()

    m = multi_sensor.MultiSensor(gpio_pins=[2, 3], mutual_duration_sec=args.touch_duration)

    # Initialize Pygame
    pygame.init()

    # Set the resolution
    resolution = (800, 480)

    # Set up the screen in fullscreen mode
    screen = pygame.display.set_mode(resolution)  #, pygame.FULLSCREEN)

    pygame.mouse.set_visible(False)

    # Create an instance of IdleScene with a payload
    scenes = {
        "idle":
        IdleScene(screen, qr_url),
        "communicating":
        GifScene(screen,
                 wheel_resources.Rlocation("cult-kiosk/wifi_small.gif"), 1,
                 "Communicating..."),
        "curse":
        CurseScene(screen),
        "scan_thumb":
        GifScene(screen,
                 wheel_resources.Rlocation("cult-kiosk/scan_thumb.gif"), 0.1,
                 "Awaiting touch..."),
    }

    global_state.current_scene = scenes["idle"]

    backend_instance = backend.Backend(args.host, args.port)

    def transition_func(state):
        scene_name = {
            State.IDLE: 'idle',
            State.FETCHING_APPLICANT: 'communicating',
            State.WAITING_TOUCH: 'scan_thumb',
            State.APPROVING_APPLICANT: 'curse'
        }[state]
        print(f"Loading scene {scene_name}")
        global_state.current_scene = scenes[scene_name]
        global_state.current_scene.reset()

    def approve(applicant):
        backend_instance.approve_applicant(applicant)
        backend_instance.refresh_meter_soon()

    machine = StateMachine(transition_func, approve,
                           backend_instance.expire_applicant, fire_solenoid,
                           timeout_sec=args.timeout)

    # The solenoid is fired by the state machine, never directly by the sensor.
    m.handlers.append(machine.touch)

    scenes['scan_thumb'].set_progress_getter(m.progress)
    scenes['scan_thumb'].set_countdown_getter(machine.seconds_left)
    meter_display = OfferingMeter(screen, pygame.font.Font(FONT_NAME, 12))

    def exit_handler():
        # Quit Pygame
        pygame.quit()
        anim_control.stop()
        GPIO.cleanup()
    atexit.register(exit_handler)

    blink_until = 0.0  # red blink keeps going until its last pulse finishes

    # Main loop
    running = True
    last_frame_time = time.time()
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYUP:
                if event.key == pygame.K_0:
                    transition_func(State.IDLE)
                if event.key == pygame.K_1:
                    transition_func(State.FETCHING_APPLICANT)
                if event.key == pygame.K_2:
                    transition_func(State.WAITING_TOUCH)
                if event.key == pygame.K_3:
                    transition_func(State.APPROVING_APPLICANT)
                if event.key == pygame.K_t:
                    print("Simulating touch")
                    machine.touch()
                if event.key == pygame.K_d:
                    print("Current applicants from backend:")
                    print(applicants)

        # Only take the next applicant when the kiosk is free; otherwise they
        # stay queued on the server (and the current name stays on screen).
        if machine.state == State.IDLE and (
                applicant := backend_instance.get_applicant()
        ) and applicant.uuid not in handled:
            handled.add(applicant.uuid)
            print(f"Got applicant from backend: {applicant}")
            applicants[applicant.uuid] = applicant
            scenes['scan_thumb'].set_title(
                f"{str(applicant.name).upper()}: Scan Thumb to Enroll")
            scenes['curse'].set_name(applicant.name)
            machine.process_applicant(applicant)

        if machine.state == State.WAITING_TOUCH:
            if m.progress() > 0:
                anim_control.set_animation(2)
            else:
                anim_control.set_animation(1)
        elif m.touching():
            anim_control.set_animation(3)  # wrong time to touch: blink red
            blink_until = time.time() + 3600
        elif anim_control.current_animation == 3 and blink_until > time.time():
            if blink_until > time.time() + 60:  # just released: finish this pulse
                blink_until = anim_control.started + animation_controller.blink_pulse_end(
                    anim_control.elapsed())
        else:
            anim_control.set_animation(0)

        # Clear the screen
        screen.fill((0, 0, 0))

        # Draw the current scene
        if global_state.current_scene:
            global_state.current_scene.draw()
        if machine.state == State.IDLE:  # only on the idle (QR) screen
            meter_display.draw(backend_instance.get_meter())

        # Update the display
        pygame.display.flip()

        current_time = time.time()
        global_state.dt = current_time - last_frame_time
        last_frame_time = current_time

        machine.poll()

        time.sleep(0.01)


if __name__ == "__main__":
    main()
