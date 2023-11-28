import pygame
import qrcode
from io import BytesIO


class Scene:
    def __init__(self, screen):
        self.screen = screen

    def draw(self):
        pass


class IdleScene(Scene):
    def __init__(self, screen, payload):
        super().__init__(screen)
        self.qr_image = self.generate_qr_code(payload)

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

    def draw(self):
        # Calculate the position for centering the image
        image_size = self.qr_image.get_size()
        position = (self.screen.get_width() // 2 - image_size[0] // 2,
                    self.screen.get_height() // 2 - image_size[1] // 2)

        # Draw the QR code image to the screen at the center position
        self.screen.blit(self.qr_image, position)


if __name__ == "__main__":
    # Initialize Pygame
    pygame.init()

    # Set the resolution
    resolution = (800, 480)

    # Set up the screen in fullscreen mode
    screen = pygame.display.set_mode(resolution)  #, pygame.FULLSCREEN)

    # Create an instance of IdleScene with a payload
    payload = "Your Payload String Here"
    current_scene = IdleScene(screen, payload)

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
