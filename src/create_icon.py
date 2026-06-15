import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
from paths import ASSETS_DIR

pygame.init()
s = pygame.Surface((256, 256), pygame.SRCALPHA)
s.fill((28, 31, 39))
pygame.draw.circle(s, (246, 196, 68), (128, 128), 108)
pygame.draw.circle(s, (117, 34, 42), (128, 128), 96)
pygame.draw.rect(s, (93, 130, 72), (75, 83, 82, 104), border_radius=18)
pygame.draw.circle(s, (211, 166, 119), (116, 68), 34)
pygame.draw.line(s, (35, 38, 43), (115, 120), (205, 88), 20)
pygame.draw.circle(s, (255, 224, 92), (211, 86), 13)
font = pygame.font.Font(None, 80)
font.set_bold(True)
text = font.render("MS", True, (245, 242, 224))
s.blit(text, text.get_rect(center=(128, 211)))
pygame.image.save(s, str(ASSETS_DIR / "icon.png"))
