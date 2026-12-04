import argparse
import atexit
import pygame
import enum
import qrcode
from qrcode.image import pil as qrcode_pil
import dataclasses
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
TITLE_TEXT = "DigiCult® Enrollment System"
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

        self.progbar = progress_bar.ProgressBar(100, 400, 600, 32,
                                                (100, 100, 100), (0, 220, 0))

        self.reset()

    def set_progress_getter(self, progress_getter):
        self.progress_getter = progress_getter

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


class State(enum.Enum):
    IDLE = 0
    FETCHING_APPLICANT = 1
    WAITING_TOUCH = 2
    APPROVING_APPLICANT = 3


class StateMachine:

    def __init__(self, transition_func, approve_handler):
        self.state = State.IDLE
        self.next_state = None
        self.transition_time = 0
        self.transition_func = transition_func
        self.applicant = None
        self.approve_handler = approve_handler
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

        self.applicant_timeout_deadline = self.transition_time + 120

    def touch(self):
        if self.state != State.WAITING_TOUCH:
            return

        self.set_state(State.APPROVING_APPLICANT)
        self.next_state = State.IDLE
        self.transition_time = time.time() + 5

        self.approve_handler(self.applicant)

    def poll(self):
        if self.next_state is not None and time.time() > self.transition_time:
            self.set_state(self.next_state)
            self.next_state = None

        if (self.state == State.WAITING_TOUCH
                and time.time() > self.applicant_timeout_deadline):
            self.approve_handler(self.applicant)
            self.set_state(State.IDLE)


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
    parser.add_argument("--touch-duration",
                        type=float,
                        default=3.0,
                        help="Touch duration in seconds.")


    args = parser.parse_args()
    qr_url = args.qr_url or (f"https://{args.host}/"
                             if args.port == 443 else args.host)

    applicants = {}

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
            State.APPROVING_APPLICANT: 'communicating'
        }[state]
        print(f"Loading scene {scene_name}")
        global_state.current_scene = scenes[scene_name]
        global_state.current_scene.reset()

    machine = StateMachine(transition_func, backend_instance.approve_applicant)

    m.handlers.append(machine.touch)
    m.handlers.append(fire_solenoid)

    scenes['scan_thumb'].set_progress_getter(m.progress)

    def exit_handler():
        # Quit Pygame
        pygame.quit()
        anim_control.stop()
        GPIO.cleanup()
    atexit.register(exit_handler)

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

        if applicant := backend_instance.get_applicant():
            print(f"Got applicant from backend: {applicant}")
            applicants[applicant.uuid] = applicant
            scenes['scan_thumb'].set_title(
                f"{str(applicant.name).upper()}: Scan Thumb to Enroll")
            machine.process_applicant(applicant)

        if machine.state == State.WAITING_TOUCH:
            if m.progress() > 0:
                anim_control.set_animation(2)
            else:
                anim_control.set_animation(1)
        else:
            anim_control.set_animation(0)

        # Clear the screen
        screen.fill((0, 0, 0))

        # Draw the current scene
        if global_state.current_scene:
            global_state.current_scene.draw()

        # Update the display
        pygame.display.flip()

        current_time = time.time()
        global_state.dt = current_time - last_frame_time
        last_frame_time = current_time

        machine.poll()

        time.sleep(0.01)


if __name__ == "__main__":
    main()
