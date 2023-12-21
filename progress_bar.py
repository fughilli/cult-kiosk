import pygame

class ProgressBar:
    def __init__(self, x, y, width, height, bg_color, fg_color):
        """
        Initialize the progress bar.
        :param x: The x-coordinate of the top left corner of the progress bar.
        :param y: The y-coordinate of the top left corner of the progress bar.
        :param width: The width of the progress bar.
        :param height: The height of the progress bar.
        :param bg_color: The background color of the progress bar.
        :param fg_color: The foreground color of the progress bar (indicating progress).
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.progress = 0.0

    def set_progress(self, progress):
        """
        Set the progress level of the progress bar.
        :param progress: A float between 0.0 and 1.0, where 0.0 is 0% and 1.0 is 100%.
        """
        self.progress = max(0.0, min(1.0, progress))  # Clamp progress to [0, 1]

    def draw(self, surface):
        """
        Draw the progress bar on the given surface.
        :param surface: The Pygame surface to draw on.
        """
        # Draw the background rectangle
        pygame.draw.rect(surface, self.bg_color, self.rect)

        # Calculate the width of the foreground rectangle based on progress
        fg_width = self.rect.width * self.progress

        # Draw the foreground rectangle
        fg_rect = pygame.Rect(self.rect.x, self.rect.y, fg_width, self.rect.height)
        pygame.draw.rect(surface, self.fg_color, fg_rect)

