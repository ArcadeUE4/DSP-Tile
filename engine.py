import os
import sys
import glfw
from window import Window
from render import Renderer
from physics import PhysicsSystem
from scene_manager import SceneManager


class GameApp:
    """Главный класс приложения, который управляет жизненным циклом игры."""

    def __init__(self, title: str = "Game", tile_size: int = 128, width: int = 768, height: int = 640, debug: bool = True):
        """Инициализация приложения."""
        if not glfw.init():
            print("Ошибка иницилизации GLFW.")
            sys.exit(-1)

        self.tile_size = tile_size
        self.debug = debug
        self._f1_was_pressed = False
        self._interact_was_pressed = False

        self.window = Window(width, height, title=title)
        self.renderer = Renderer(tile_size=tile_size, debug_mode=debug)
        self.physics = PhysicsSystem(log_collisions=debug)
        self.scene_manager = SceneManager(renderer=self.renderer, tile_size=tile_size)
        self.player = None
        self.last_time = 0.0

    def set_debug_mode(self, enabled: bool):
        """Включает или отключает зелёные рамки коллизий и логи касаний."""
        self.debug = enabled
        self.renderer.debug_mode = enabled
        self.physics.log_collisions = enabled

    def _apply_scene_state(self, spawn_x: float | None = None, spawn_y: float | None = None):
        """Синхронизирует игрока, задник и размер окна с текущей загруженной сценой."""
        config = self.scene_manager.current_scene
        self.player = self.scene_manager.player

        if config:
            self.renderer.set_background(config.background_path)
            world_w, world_h = self.scene_manager.get_world_bounds()
            if world_w > 0 and world_h > 0 and self.window._window:
                glfw.set_window_size(self.window._window, world_w, world_h)
                self.window.width = world_w
                self.window.height = world_h
                self.renderer.setup_viewport(world_w, world_h)

        if self.player and spawn_x is not None and spawn_y is not None:
            self.player.x = float(spawn_x)
            self.player.y = float(spawn_y)
            self.player.vx = 0.0
            self.player.vy = 0.0

    def load_level(self, scene_path: str):
        """Загрузка уровня из файла.
        
        param scene_path: путь к файлу сцены
        """
        if not os.path.isabs(scene_path) and not os.path.exists(scene_path):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            scene_path = os.path.join(base_dir, scene_path)

        scene_name = os.path.splitext(os.path.basename(scene_path))[0]
        self.scene_manager.register_scene(scene_name, scene_path)
        self.scene_manager.load_scene(scene_name)
        self._apply_scene_state()

    def register_scenes_folder(self, folder_path: str = "scenes"):
        """Регистрирует все сцены из указанной папки.
        
        param folder_path: путь к папке с сценами
        """
        self.scene_manager.register_directory(folder_path)

    def switch_level(self, scene_name: str, spawn_x: float | None = None, spawn_y: float | None = None):
        """Переключает игру на другую зарегистрированную сцену.
        
        param scene_name: имя зарегистрированной сцены
        param spawn_x: координата X появления игрока (опционально)
        param spawn_y: координата Y появления игрока (опционально)
        """
        self.scene_manager.load_scene(scene_name)
        self._apply_scene_state(spawn_x=spawn_x, spawn_y=spawn_y)

    def _check_portal_transition(self):
        """Проверяет взаимодействие игрока с дверью/порталом перехода между сценами."""
        if not self.player or not self.window._window:
            return

        win_handle = self.window._window
        interact_pressed = (
            glfw.get_key(win_handle, glfw.KEY_E) == glfw.PRESS or
            glfw.get_key(win_handle, glfw.KEY_UP) == glfw.PRESS
        )

        if interact_pressed and not self._interact_was_pressed:
            portal = self.physics.get_overlapping_portal(self.player, self.scene_manager.entities)
            if portal and portal.target_scene:
                print(f"[SCENE] Переход в сцену '{portal.target_scene}'")
                self.switch_level(portal.target_scene, spawn_x=portal.spawn_x, spawn_y=portal.spawn_y)

        self._interact_was_pressed = interact_pressed

    def _handle_engine_hotkeys(self):
        """Служебные клавиши отладки для геймдизайнера."""
        win_handle = self.window._window

        if glfw.get_key(win_handle, glfw.KEY_ESCAPE) == glfw.PRESS:
            glfw.set_window_should_close(win_handle, True)

        f1_state = glfw.get_key(win_handle, glfw.KEY_F1) == glfw.PRESS
        if f1_state and not self._f1_was_pressed:
            self.set_debug_mode(not self.debug)
            print(f"[DEBUG] Режим отладки коллизий: {'ВКЛ' if self.debug else 'ВЫКЛ'}")
        self._f1_was_pressed = f1_state

        if self.debug and glfw.get_key(win_handle, glfw.KEY_R) == glfw.PRESS:
            self.scene_manager.respawn_player()

    def run(self):
        """Запуск игрового цикла."""
        glfw.make_context_current(self.window._window)
        self.last_time = glfw.get_time()

        if self.scene_manager.current_scene is None:
            raise RuntimeError("Сцена не загружена")

        self._apply_scene_state()

        while not self.window.should_close():
            current_time = glfw.get_time()
            dt = min(current_time - self.last_time, 0.05)
            self.last_time = current_time

            self.window.poll_events()
            self._handle_engine_hotkeys()
            self._check_portal_transition()

            active_config = self.scene_manager.current_scene
            world_w, world_h = self.scene_manager.get_world_bounds()

            if self.player:
                self.player.handle_input(self.window._window)

                if self.player.y + self.player.scaled_height < float(world_h):
                    self.player.is_grounded = False

                self.player.update(dt, floor_y=float(world_h))

                
                if world_w > 0:
                    max_x = max(0.0, float(world_w) - self.player.scaled_width)
                    self.player.x = max(0.0, min(self.player.x, max_x))

                if active_config:
                    self.physics.resolve_tilemap_collisions(
                        self.player,
                        active_config.grid,
                        active_config.solid_tiles,
                        self.tile_size,
                    )
                self.physics.resolve_player_collisions(self.player, self.scene_manager.entities)

            for entity in self.scene_manager.entities:
                if entity is not self.player:
                    entity.update(dt)

            self.renderer.begin_frame()

            self.renderer.render_background()
            
            self.renderer.render_entities(behind_bg=True)
            
            if active_config:
                self.renderer.render_grid(active_config.grid, active_config.rows, active_config.cols)

            
            self.renderer.render_entities(behind_bg=False)

            self.window.swap_buffers()

        glfw.terminate()