from PIL import Image, ImageDraw
import io
import sys


def create_wifi_frames(size=150,
                       wave_color='green',
                       background_color='white',
                       wave_count=3):
    """ Create frames for the WiFi symbol animation. """
    frames = []

    # Radius step for each wave
    radius_step = size // (2 * wave_count)

    for highlighted_wave in range(wave_count):
        frame = Image.new('RGBA', (size, size), color=background_color)
        draw = ImageDraw.Draw(frame)

        draw.arc([45, 45, size - 45, size - 45],
                     start=0,
                     end=360,
                     width=3,
                     fill=wave_color)

        for wave in range(wave_count):
            # Determine the color of the current wave
            color = wave_color if wave == highlighted_wave else 'gray'

            # Draw the wave
            radius = size // 2 - radius_step * (wave + 1)
            draw.arc([radius, radius, size - radius, size - radius],
                     start=180+60,
                     end=180+120,
                     width=10,
                     fill=color)

        frames.append(frame)

    return frames


def create_wifi_animation(frames, duration=500, loop=0):
    """ Create a GIF animation from the given frames. """
    output = io.BytesIO()
    frames[0].save(output,
                   format='GIF',
                   append_images=frames[1:],
                   save_all=True,
                   duration=duration,
                   loop=loop,
                   transparency=0)
    return output


# Generate frames and create GIF
frames = create_wifi_frames()
animated_gif = create_wifi_animation(frames)

# Save the GIF
gif_path = sys.argv[1]
with open(gif_path, "wb") as f:
    f.write(animated_gif.getvalue())

gif_path
