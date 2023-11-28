import pygame

# Initialize Pygame
pygame.init()

# Set the resolution
resolution = (800, 480)

# Set up the screen in fullscreen mode
screen = pygame.display.set_mode(resolution, pygame.FULLSCREEN)

# Main loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

# Quit Pygame
pygame.quit()
