import pygame
import qrcode
import dataclasses
from io import BytesIO

from rules_python.python import runfiles

r = runfiles.Create()

FONT_NAME = r.Rlocation("cult-kiosk/PixelOperator8.ttf")
TITLE_TEXT = "DigiCult® Enrollment System"
VERSION_TEXT = "daemonic-v.66.6+g93a81b9"
QR_PAYLOAD = "https://digi.cult/enroll"


class Scene:
    def __init__(self, screen):
        self.screen = screen

    def draw(self):
        pass


@dataclasses.dataclass
class Element:
    surface: pygame.Surface
    position: tuple[int, int]


class IdleScene(Scene):
    def __init__(self, screen, payload):
        super().__init__(screen)
        self.title_font = pygame.font.Font(FONT_NAME,
                                           24)  # Default font and size
        self.version_font = pygame.font.Font(FONT_NAME,
                                             12)  # Default font and size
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
        qr_img = qr.make_image(fill_color="black", back_color="white")
        qr_img = qr_img.convert('RGB')
        mode = qr_img.mode
        size = qr_img.size
        data = qr_img.tobytes()

        # Create a Pygame image from the QR code
        return pygame.image.fromstring(data, size, mode)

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

    def draw(self):
        for element in self.elements:
            self.screen.blit(element.surface, element.position)


if __name__ == "__main__":
    # Initialize Pygame
    pygame.init()

    # Set the resolution
    resolution = (800, 480)

    # Set up the screen in fullscreen mode
    screen = pygame.display.set_mode(resolution)  #, pygame.FULLSCREEN)

    # Create an instance of IdleScene with a payload
    current_scene = IdleScene(screen, QR_PAYLOAD)

    # Main loop
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Clear the screen
        screen.fill((0, 0, 0))

        # Draw the current scene
        if current_scene:
            current_scene.draw()

        # Update the display
        pygame.display.flip()

    # Quit Pygame
    pygame.quit()
