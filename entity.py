import glfw
from animation import SpriteAnimation


class Entity:
    """Базовый изолированный класс для всех динамических объектов игрового мира."""

    def __init__(
        self,
        x: float,
        y: float,
        width: float = 32.0,
        height: float = 32.0,
        scale: float = 1.0,
        z: int = 0,
        behind_background: bool = False,
        is_solid: bool = True,
        is_processing: bool = True,
        entity_type: str = "entity",
        target_scene: str | None = None,
        spawn_x: float | None = None,
        spawn_y: float | None = None,
    ):
        self.entity_type = entity_type
        self.x = float(x)
        self.y = float(y)
        self.width = float(width)
        self.height = float(height)
        self.scale = float(scale)
        self.z = int(z)
        self.behind_background = bool(behind_background)
        self.is_solid = bool(is_solid)
        self.target_scene = target_scene
        self.spawn_x = float(spawn_x) if spawn_x is not None else None
        self.spawn_y = float(spawn_y) if spawn_y is not None else None

        self.vx = 0.0
        self.vy = 0.0
        self.is_processing = is_processing
        self.facing_right = True

        self.animations = {}
        self.current_state = None
        self.animation = None

    @property
    def scaled_width(self) -> float:
        return self.width * self.scale

    @property
    def scaled_height(self) -> float:
        return self.height * self.scale

    def get_bounds(self) -> tuple[float, float, float, float]:
        return (self.x, self.y, self.scaled_width, self.scaled_height)

    def add_animation(self, state: str, animation: SpriteAnimation, set_active: bool = False):
        self.animations[state] = animation
        if set_active or self.animation is None:
            self.set_state(state)

    def set_animation(self, animation: SpriteAnimation, state: str = "default"):
        self.add_animation(state, animation, set_active=True)

    def set_state(self, state: str):
        if state not in self.animations or self.current_state == state:
            return
        self.current_state = state
        self.animation = self.animations[state]
        self.animation.reset()
        self.width = float(self.animation.width)
        self.height = float(self.animation.height)
        self.scale = float(getattr(self.animation, "scale", 1.0))

    def get_current_uv(self) -> tuple[float, float, float, float]:
        if self.animation and hasattr(self.animation, "get_current_uv"):
            return self.animation.get_current_uv()
        return (0.0, 0.0, 1.0, 1.0)

    def update(self, dt: float):
        if not self.is_processing:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.animation:
            self.animation.update(dt)

    def get_current_texture(self):
        if self.animation:
            return self.animation.get_current_texture()
        return None

    get_texture = get_current_texture


class Player(Entity):
    """Класс управляемого персонажа игрока."""

    def __init__(
        self,
        x: float,
        y: float,
        speed: float = 250.0,
        z: int = 0,
        behind_background: bool = False,
        is_solid: bool = True,
        is_processing: bool = True,
        target_scene: str | None = None,
        spawn_x: float | None = None,
        spawn_y: float | None = None,
    ):
        super().__init__(
            x,
            y,
            z=z,
            behind_background=behind_background,
            is_solid=is_solid,
            is_processing=is_processing,
            entity_type="player",
            target_scene=target_scene,
            spawn_x=spawn_x,
            spawn_y=spawn_y,
        )

        self.speed = float(speed)
        self.jump_force = -450.0
        self.gravity = 980.0
        self.is_grounded = False

    def handle_input(self, window_handle):
        if not self.is_processing:
            return

        self.vx = 0.0

        if (glfw.get_key(window_handle, glfw.KEY_A) == glfw.PRESS or
                glfw.get_key(window_handle, glfw.KEY_LEFT) == glfw.PRESS):
            self.vx = -self.speed
            self.facing_right = False

        if (glfw.get_key(window_handle, glfw.KEY_D) == glfw.PRESS or
                glfw.get_key(window_handle, glfw.KEY_RIGHT) == glfw.PRESS):
            self.vx = self.speed
            self.facing_right = True

        if glfw.get_mouse_button(window_handle, glfw.MOUSE_BUTTON_RIGHT) == glfw.PRESS:
            cursor_x, _ = glfw.get_cursor_pos(window_handle)
            center_x = self.x + self.scaled_width / 2.0
            if cursor_x < center_x - 12.0:
                self.vx = -self.speed
                self.facing_right = False
            elif cursor_x > center_x + 12.0:
                self.vx = self.speed
                self.facing_right = True

        lmb_pressed = glfw.get_mouse_button(window_handle, glfw.MOUSE_BUTTON_LEFT) == glfw.PRESS
        key_jump_pressed = (
            glfw.get_key(window_handle, glfw.KEY_SPACE) == glfw.PRESS or
            glfw.get_key(window_handle, glfw.KEY_W) == glfw.PRESS or
            glfw.get_key(window_handle, glfw.KEY_UP) == glfw.PRESS
        )

        if (key_jump_pressed or lmb_pressed) and self.is_grounded:
            self.vy = self.jump_force
            self.is_grounded = False

    def update(self, dt: float, floor_y: float = None):
        if not self.is_processing:
            return

        self.vy += self.gravity * dt
        super().update(dt)

        if not self.is_grounded and "jump" in self.animations:
            self.set_state("jump")
        elif self.vx != 0 and "run" in self.animations:
            self.set_state("run")
        elif "idle" in self.animations:
            self.set_state("idle")

        if floor_y is not None:
            if self.y + self.scaled_height >= floor_y:
                self.y = floor_y - self.scaled_height
                self.vy = 0.0
                self.is_grounded = True


class Platform(Entity):
    """Класс платформы."""

    def __init__(
        self,
        x: float,
        y: float,
        animation: SpriteAnimation = None,
        tex_id: int = None,
        width: int = 128,
        height: int = 64,
        z: int = 0,
        behind_background: bool = False,
        is_solid: bool = True,
        is_processing: bool = True,
        target_scene: str | None = None,
        spawn_x: float | None = None,
        spawn_y: float | None = None,
    ):
        super().__init__(
            x,
            y,
            width=width,
            height=height,
            z=z,
            behind_background=behind_background,
            is_solid=is_solid,
            is_processing=is_processing,
            entity_type="platform",
            target_scene=target_scene,
            spawn_x=spawn_x,
            spawn_y=spawn_y,
        )

        if animation:
            self.set_animation(animation)
        elif tex_id is not None:
            self.set_animation(
                SpriteAnimation(
                    texture_id=tex_id,
                    frame_count=1,
                    rows=1,
                    cols=1,
                    frame_duration=1.0,
                    looping=False,
                    width=width,
                    height=height,
                )
            )