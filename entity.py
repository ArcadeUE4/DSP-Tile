import glfw
from animation import SpriteAnimation


class Entity:
    """Базовый класс для всех динамических объектов игрового мира."""

    def __init__(self, x: float, y: float, width: int = 128, height: int = 128):
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.height = height
        self.vx = 0.0
        self.vy = 0.0
        self.animation: SpriteAnimation | None = None

    def set_animation(self, animation: SpriteAnimation):
        """Привязка объекта анимации к сущности."""
        self.animation = animation
        self.width = animation.width
        self.height = animation.height

    def update(self, dt: float):
        """Базовое обновление позиции и анимации."""
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.animation:
            self.animation.update(dt)

    def get_texture(self):
        """Возвращает текущую текстуру активного кадра."""
        if self.animation:
            return self.animation.get_current_texture()
        return None


class Player(Entity):
    """Класс управляемого персонажа игрока."""

    def __init__(self, x: float, y: float, speed: float = 250.0):
        super().__init__(x, y)
        self.speed = speed

        self.jump_force = -450.0
        self.gravity = 980.0
        self.is_grounded = False

    def handle_input(self, window_handle):
        """Управление через GLFW."""
        self.vx = 0.0

        # Перемещение влево
        if (glfw.get_key(window_handle, glfw.KEY_A) == glfw.PRESS or 
            glfw.get_key(window_handle, glfw.KEY_LEFT) == glfw.PRESS):
            self.vx = -self.speed

        # Перемещение вправо
        if (glfw.get_key(window_handle, glfw.KEY_D) == glfw.PRESS or 
            glfw.get_key(window_handle, glfw.KEY_RIGHT) == glfw.PRESS):
            self.vx = self.speed

        # Прыжок
        jump_pressed = (glfw.get_key(window_handle, glfw.KEY_SPACE) == glfw.PRESS or 
                        glfw.get_key(window_handle, glfw.KEY_W) == glfw.PRESS or 
                        glfw.get_key(window_handle, glfw.KEY_UP) == glfw.PRESS)

        if jump_pressed and self.is_grounded:
            self.vy = self.jump_force
            self.is_grounded = False

    def update(self, dt: float, floor_y: float = None):
        """Обновление физики с учетом гравитации и пола."""
        self.vy += self.gravity * dt

        super().update(dt)

        # Проверка пола
        if floor_y is not None:
            if self.y + self.height >= floor_y:
                self.y = floor_y - self.height
                self.vy = 0.0
                self.is_grounded = True


class Platform(Entity):
    """Класс платформы."""

    def __init__(self, x: float, y: float, animation: SpriteAnimation = None, tex_id: int = None, width: int = 128, height: int = 64):
        super().__init__(x, y, width=width, height=height)

        if animation:
            self.set_animation(animation)
        elif tex_id is not None:
            self.animation = SpriteAnimation(
                frames=[tex_id],
                frame_duration=1.0,
                looping=False,
                width=width,
                height=height,
            )