"""
Breakout - Classic Arcade Game Clone
=====================================
A complete implementation of the classic Breakout game using Pygame.
Includes sound effects generated programmatically (no external files needed).

Requirements:
    pip install pygame numpy

Run:
    python breakout.py

Controls:
    - Left/Right Arrow Keys or A/D: Move paddle
    - Space: Launch ball / Pause game
    - R: Restart game
    - ESC: Quit
"""

import pygame
import numpy as np
import random
import sys
from dataclasses import dataclass
from typing import List, Tuple, Optional
from enum import Enum, auto


# Initialize Pygame and its mixer
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)


# =============================================================================
# CONSTANTS
# =============================================================================

# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

# Colors (RGB)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)

# Brick colors by row (from top to bottom)
BRICK_COLORS = [
    (255, 0, 0),      # Red
    (255, 0, 0),      # Red
    (255, 165, 0),    # Orange
    (255, 165, 0),    # Orange
    (0, 255, 0),      # Green
    (0, 255, 0),      # Green
    (255, 255, 0),    # Yellow
    (255, 255, 0),    # Yellow
]

# Points by row (from top to bottom)
BRICK_POINTS = [7, 7, 5, 5, 3, 3, 1, 1]

# Paddle settings
PADDLE_WIDTH = 100
PADDLE_HEIGHT = 15
PADDLE_SPEED = 8
PADDLE_Y = SCREEN_HEIGHT - 40

# Ball settings
BALL_RADIUS = 8
BALL_INITIAL_SPEED = 5
BALL_MAX_SPEED = 12
BALL_SPEED_INCREMENT = 0.5

# Brick settings
BRICK_ROWS = 8
BRICK_COLS = 14
BRICK_WIDTH = 54
BRICK_HEIGHT = 20
BRICK_PADDING = 2
BRICK_OFFSET_TOP = 80
BRICK_OFFSET_LEFT = (SCREEN_WIDTH - (BRICK_COLS * (BRICK_WIDTH + BRICK_PADDING))) // 2

# Game settings
INITIAL_LIVES = 3
FPS = 60


# =============================================================================
# SOUND GENERATION
# =============================================================================

class SoundGenerator:
    """Generate retro-style sound effects programmatically using numpy."""
    
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate
    
    def _create_sound(self, samples: np.ndarray) -> pygame.mixer.Sound:
        """Convert numpy array to pygame Sound object."""
        # Ensure samples are in the correct format
        samples = np.clip(samples, -1.0, 1.0)
        # Convert to 16-bit integers
        samples_int = (samples * 32767).astype(np.int16)
        # Create stereo by duplicating the channel
        stereo_samples = np.column_stack((samples_int, samples_int))
        # Create and return the sound
        return pygame.mixer.Sound(buffer=stereo_samples.tobytes())
    
    def create_paddle_hit(self) -> pygame.mixer.Sound:
        """Create a short 'pong' sound for paddle hits."""
        duration = 0.08
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # Create a short blip with frequency sweep
        freq_start = 440
        freq_end = 220
        freq = np.linspace(freq_start, freq_end, len(t))
        
        # Generate tone with envelope
        envelope = np.exp(-t * 30)
        samples = np.sin(2 * np.pi * freq * t) * envelope * 0.5
        
        return self._create_sound(samples)
    
    def create_brick_hit(self) -> pygame.mixer.Sound:
        """Create a higher-pitched sound for brick destruction."""
        duration = 0.1
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # Higher frequency with quick decay
        freq = 660
        envelope = np.exp(-t * 25)
        
        # Add harmonics for richer sound
        samples = (np.sin(2 * np.pi * freq * t) * 0.6 +
                   np.sin(2 * np.pi * freq * 2 * t) * 0.3 +
                   np.sin(2 * np.pi * freq * 3 * t) * 0.1) * envelope * 0.4
        
        return self._create_sound(samples)
    
    def create_wall_hit(self) -> pygame.mixer.Sound:
        """Create a softer sound for wall bounces."""
        duration = 0.05
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        freq = 330
        envelope = np.exp(-t * 40)
        samples = np.sin(2 * np.pi * freq * t) * envelope * 0.3
        
        return self._create_sound(samples)
    
    def create_lose_life(self) -> pygame.mixer.Sound:
        """Create a descending tone for losing a life."""
        duration = 0.5
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # Descending frequency
        freq = np.linspace(440, 110, len(t))
        envelope = np.exp(-t * 4)
        
        samples = np.sin(2 * np.pi * freq * t) * envelope * 0.5
        
        return self._create_sound(samples)
    
    def create_game_over(self) -> pygame.mixer.Sound:
        """Create a sad game over sound."""
        duration = 1.0
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # Three descending notes
        note_len = len(t) // 3
        samples = np.zeros(len(t))
        
        freqs = [330, 262, 196]  # E4, C4, G3
        for i, freq in enumerate(freqs):
            start = i * note_len
            end = start + note_len
            t_note = np.linspace(0, duration/3, note_len, False)
            envelope = np.exp(-t_note * 3)
            samples[start:end] = np.sin(2 * np.pi * freq * t_note) * envelope
        
        return self._create_sound(samples * 0.4)
    
    def create_victory(self) -> pygame.mixer.Sound:
        """Create a triumphant victory sound."""
        duration = 1.0
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        # Ascending arpeggio
        note_len = len(t) // 4
        samples = np.zeros(len(t))
        
        freqs = [262, 330, 392, 523]  # C4, E4, G4, C5
        for i, freq in enumerate(freqs):
            start = i * note_len
            end = start + note_len
            t_note = np.linspace(0, duration/4, note_len, False)
            envelope = np.exp(-t_note * 2)
            samples[start:end] = np.sin(2 * np.pi * freq * t_note) * envelope
        
        return self._create_sound(samples * 0.4)


# =============================================================================
# GAME OBJECTS
# =============================================================================

class GameState(Enum):
    """Enumeration of possible game states."""
    READY = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    VICTORY = auto()


@dataclass
class Brick:
    """Represents a single brick in the game."""
    x: float
    y: float
    width: float
    height: float
    color: Tuple[int, int, int]
    points: int
    is_destroyed: bool = False
    
    def get_rect(self) -> pygame.Rect:
        """Return the brick's rectangle for collision detection."""
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the brick on the given surface."""
        if not self.is_destroyed:
            # Main brick
            pygame.draw.rect(surface, self.color, 
                           (self.x, self.y, self.width, self.height))
            # Highlight (top and left edges)
            highlight = tuple(min(c + 50, 255) for c in self.color)
            pygame.draw.line(surface, highlight, 
                           (self.x, self.y), (self.x + self.width, self.y), 2)
            pygame.draw.line(surface, highlight,
                           (self.x, self.y), (self.x, self.y + self.height), 2)
            # Shadow (bottom and right edges)
            shadow = tuple(max(c - 50, 0) for c in self.color)
            pygame.draw.line(surface, shadow,
                           (self.x, self.y + self.height), 
                           (self.x + self.width, self.y + self.height), 2)
            pygame.draw.line(surface, shadow,
                           (self.x + self.width, self.y),
                           (self.x + self.width, self.y + self.height), 2)


class Paddle:
    """The player-controlled paddle."""
    
    def __init__(self):
        self.width = PADDLE_WIDTH
        self.height = PADDLE_HEIGHT
        self.x = (SCREEN_WIDTH - self.width) / 2
        self.y = PADDLE_Y
        self.speed = PADDLE_SPEED
        self.color = WHITE
    
    def move(self, direction: int) -> None:
        """Move the paddle left (-1) or right (1)."""
        self.x += direction * self.speed
        # Keep paddle within screen bounds
        self.x = max(0, min(SCREEN_WIDTH - self.width, self.x))
    
    def get_rect(self) -> pygame.Rect:
        """Return the paddle's rectangle for collision detection."""
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def get_center_x(self) -> float:
        """Return the x-coordinate of the paddle's center."""
        return self.x + self.width / 2
    
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the paddle on the given surface."""
        # Main paddle body
        pygame.draw.rect(surface, self.color,
                        (self.x, self.y, self.width, self.height),
                        border_radius=5)
        # Add a slight gradient effect
        highlight = pygame.Rect(self.x + 2, self.y + 2, self.width - 4, 4)
        pygame.draw.rect(surface, (200, 200, 200), highlight, border_radius=2)
    
    def reset(self) -> None:
        """Reset paddle to starting position."""
        self.x = (SCREEN_WIDTH - self.width) / 2


class Ball:
    """The game ball."""
    
    def __init__(self):
        self.radius = BALL_RADIUS
        self.reset()
    
    def reset(self) -> None:
        """Reset ball to starting position and state."""
        self.x = SCREEN_WIDTH / 2
        self.y = PADDLE_Y - self.radius - 5
        self.speed = BALL_INITIAL_SPEED
        # Random initial angle between -45 and 45 degrees from vertical
        angle = random.uniform(-0.5, 0.5)
        self.dx = self.speed * angle
        self.dy = -self.speed
        self.attached_to_paddle = True
    
    def launch(self) -> None:
        """Launch the ball from the paddle."""
        if self.attached_to_paddle:
            self.attached_to_paddle = False
            # Slight random angle on launch
            angle = random.uniform(-0.3, 0.3)
            self.dx = self.speed * angle
            self.dy = -self.speed
    
    def update(self, paddle: Paddle) -> None:
        """Update ball position."""
        if self.attached_to_paddle:
            self.x = paddle.get_center_x()
            self.y = PADDLE_Y - self.radius - 1
        else:
            self.x += self.dx
            self.y += self.dy
    
    def bounce_x(self) -> None:
        """Reverse horizontal direction."""
        self.dx = -self.dx
    
    def bounce_y(self) -> None:
        """Reverse vertical direction."""
        self.dy = -self.dy
    
    def increase_speed(self) -> None:
        """Slightly increase ball speed."""
        if self.speed < BALL_MAX_SPEED:
            self.speed += BALL_SPEED_INCREMENT
            # Normalize velocity to new speed
            current_speed = (self.dx**2 + self.dy**2)**0.5
            if current_speed > 0:
                self.dx = (self.dx / current_speed) * self.speed
                self.dy = (self.dy / current_speed) * self.speed
    
    def get_rect(self) -> pygame.Rect:
        """Return ball's bounding rectangle."""
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the ball on the given surface."""
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius)
        # Add a small highlight for depth
        highlight_pos = (int(self.x - self.radius/3), int(self.y - self.radius/3))
        pygame.draw.circle(surface, (200, 200, 200), highlight_pos, self.radius//3)


# =============================================================================
# MAIN GAME CLASS
# =============================================================================

class BreakoutGame:
    """Main game class that handles all game logic and rendering."""
    
    def __init__(self):
        # Set up display
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Breakout")
        self.clock = pygame.time.Clock()
        
        # Initialize font
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        
        # Initialize sounds
        self.sound_gen = SoundGenerator()
        self.sounds = {
            'paddle': self.sound_gen.create_paddle_hit(),
            'brick': self.sound_gen.create_brick_hit(),
            'wall': self.sound_gen.create_wall_hit(),
            'lose_life': self.sound_gen.create_lose_life(),
            'game_over': self.sound_gen.create_game_over(),
            'victory': self.sound_gen.create_victory(),
        }
        
        # Initialize game objects
        self.paddle = Paddle()
        self.ball = Ball()
        self.bricks: List[Brick] = []
        
        # Game state
        self.state = GameState.READY
        self.score = 0
        self.lives = INITIAL_LIVES
        self.high_score = 0
        
        # Initialize bricks
        self._create_bricks()
    
    def _create_bricks(self) -> None:
        """Create the brick layout."""
        self.bricks = []
        for row in range(BRICK_ROWS):
            for col in range(BRICK_COLS):
                x = BRICK_OFFSET_LEFT + col * (BRICK_WIDTH + BRICK_PADDING)
                y = BRICK_OFFSET_TOP + row * (BRICK_HEIGHT + BRICK_PADDING)
                brick = Brick(
                    x=x, y=y,
                    width=BRICK_WIDTH, height=BRICK_HEIGHT,
                    color=BRICK_COLORS[row],
                    points=BRICK_POINTS[row]
                )
                self.bricks.append(brick)
    
    def _check_wall_collision(self) -> None:
        """Check and handle ball collision with walls."""
        # Left wall
        if self.ball.x - self.ball.radius <= 0:
            self.ball.x = self.ball.radius
            self.ball.bounce_x()
            self.sounds['wall'].play()
        
        # Right wall
        if self.ball.x + self.ball.radius >= SCREEN_WIDTH:
            self.ball.x = SCREEN_WIDTH - self.ball.radius
            self.ball.bounce_x()
            self.sounds['wall'].play()
        
        # Top wall
        if self.ball.y - self.ball.radius <= 0:
            self.ball.y = self.ball.radius
            self.ball.bounce_y()
            self.sounds['wall'].play()
        
        # Bottom (lose life)
        if self.ball.y + self.ball.radius >= SCREEN_HEIGHT:
            self._lose_life()
    
    def _check_paddle_collision(self) -> None:
        """Check and handle ball collision with paddle."""
        if self.ball.dy > 0:  # Only check when ball is moving down
            ball_rect = self.ball.get_rect()
            paddle_rect = self.paddle.get_rect()
            
            if ball_rect.colliderect(paddle_rect):
                # Calculate where on the paddle the ball hit (-1 to 1)
                hit_pos = (self.ball.x - self.paddle.get_center_x()) / (self.paddle.width / 2)
                hit_pos = max(-1, min(1, hit_pos))  # Clamp to [-1, 1]
                
                # Adjust ball angle based on hit position
                # Hit on edges = more horizontal, center = more vertical
                max_angle = 0.8  # Maximum horizontal component
                self.ball.dx = self.ball.speed * hit_pos * max_angle
                self.ball.dy = -abs(self.ball.dy)  # Always bounce up
                
                # Ensure minimum vertical speed
                if abs(self.ball.dy) < self.ball.speed * 0.3:
                    self.ball.dy = -self.ball.speed * 0.3
                
                # Normalize to current speed
                current_speed = (self.ball.dx**2 + self.ball.dy**2)**0.5
                self.ball.dx = (self.ball.dx / current_speed) * self.ball.speed
                self.ball.dy = (self.ball.dy / current_speed) * self.ball.speed
                
                # Ensure ball is above paddle
                self.ball.y = self.paddle.y - self.ball.radius
                
                self.sounds['paddle'].play()
    
    def _check_brick_collision(self) -> None:
        """Check and handle ball collision with bricks."""
        ball_rect = self.ball.get_rect()
        
        for brick in self.bricks:
            if brick.is_destroyed:
                continue
            
            brick_rect = brick.get_rect()
            if ball_rect.colliderect(brick_rect):
                # Destroy brick and update score
                brick.is_destroyed = True
                self.score += brick.points
                self.sounds['brick'].play()
                
                # Determine collision side for proper bounce
                # Calculate overlap on each side
                overlap_left = ball_rect.right - brick_rect.left
                overlap_right = brick_rect.right - ball_rect.left
                overlap_top = ball_rect.bottom - brick_rect.top
                overlap_bottom = brick_rect.bottom - ball_rect.top
                
                min_overlap_x = min(overlap_left, overlap_right)
                min_overlap_y = min(overlap_top, overlap_bottom)
                
                if min_overlap_x < min_overlap_y:
                    self.ball.bounce_x()
                else:
                    self.ball.bounce_y()
                
                # Speed up ball periodically
                if self.score % 20 == 0:
                    self.ball.increase_speed()
                
                # Check for victory
                if all(b.is_destroyed for b in self.bricks):
                    self._victory()
                
                break  # Only handle one collision per frame
    
    def _lose_life(self) -> None:
        """Handle losing a life."""
        self.lives -= 1
        
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
            self.sounds['game_over'].play()
            if self.score > self.high_score:
                self.high_score = self.score
        else:
            self.sounds['lose_life'].play()
            self.ball.reset()
            self.paddle.reset()
            self.state = GameState.READY
    
    def _victory(self) -> None:
        """Handle winning the game."""
        self.state = GameState.VICTORY
        self.sounds['victory'].play()
        if self.score > self.high_score:
            self.high_score = self.score
    
    def _reset_game(self) -> None:
        """Reset the game to initial state."""
        self.paddle.reset()
        self.ball.reset()
        self._create_bricks()
        self.score = 0
        self.lives = INITIAL_LIVES
        self.state = GameState.READY
    
    def _handle_input(self) -> bool:
        """Handle player input. Returns False if game should quit."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                
                if event.key == pygame.K_SPACE:
                    if self.state == GameState.READY:
                        self.ball.launch()
                        self.state = GameState.PLAYING
                    elif self.state == GameState.PLAYING:
                        self.state = GameState.PAUSED
                    elif self.state == GameState.PAUSED:
                        self.state = GameState.PLAYING
                
                if event.key == pygame.K_r:
                    self._reset_game()
        
        # Handle continuous key presses for paddle movement
        if self.state in (GameState.READY, GameState.PLAYING):
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.paddle.move(-1)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.paddle.move(1)
        
        return True
    
    def _update(self) -> None:
        """Update game state."""
        if self.state == GameState.PLAYING:
            self.ball.update(self.paddle)
            self._check_wall_collision()
            self._check_paddle_collision()
            self._check_brick_collision()
        elif self.state == GameState.READY:
            self.ball.update(self.paddle)
    
    def _draw_hud(self) -> None:
        """Draw the heads-up display (score, lives, etc.)."""
        # Score
        score_text = self.font_small.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (20, 20))
        
        # High score
        high_score_text = self.font_small.render(f"High: {self.high_score}", True, GRAY)
        self.screen.blit(high_score_text, (SCREEN_WIDTH // 2 - high_score_text.get_width() // 2, 20))
        
        # Lives
        lives_text = self.font_small.render(f"Lives: {self.lives}", True, WHITE)
        self.screen.blit(lives_text, (SCREEN_WIDTH - lives_text.get_width() - 20, 20))
    
    def _draw_message(self, main_text: str, sub_text: str = "") -> None:
        """Draw a centered message on screen."""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill(BLACK)
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # Main text
        text_surface = self.font_large.render(main_text, True, WHITE)
        text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
        self.screen.blit(text_surface, text_rect)
        
        # Sub text
        if sub_text:
            sub_surface = self.font_small.render(sub_text, True, GRAY)
            sub_rect = sub_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30))
            self.screen.blit(sub_surface, sub_rect)
    
    def _draw(self) -> None:
        """Render the game."""
        # Clear screen
        self.screen.fill(BLACK)
        
        # Draw game objects
        for brick in self.bricks:
            brick.draw(self.screen)
        
        self.paddle.draw(self.screen)
        self.ball.draw(self.screen)
        
        # Draw HUD
        self._draw_hud()
        
        # Draw state-specific overlays
        if self.state == GameState.READY:
            self._draw_message("READY", "Press SPACE to launch")
        elif self.state == GameState.PAUSED:
            self._draw_message("PAUSED", "Press SPACE to continue")
        elif self.state == GameState.GAME_OVER:
            self._draw_message("GAME OVER", f"Final Score: {self.score} | Press R to restart")
        elif self.state == GameState.VICTORY:
            self._draw_message("VICTORY!", f"Final Score: {self.score} | Press R to play again")
        
        # Update display
        pygame.display.flip()
    
    def run(self) -> None:
        """Main game loop."""
        running = True
        
        while running:
            running = self._handle_input()
            self._update()
            self._draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    """Entry point for the game."""
    print("=" * 50)
    print("BREAKOUT")
    print("=" * 50)
    print("\nControls:")
    print("  Left/Right Arrow or A/D - Move paddle")
    print("  Space - Launch ball / Pause")
    print("  R - Restart game")
    print("  ESC - Quit")
    print("\n" + "=" * 50)
    
    game = BreakoutGame()
    game.run()


if __name__ == "__main__":
    main()