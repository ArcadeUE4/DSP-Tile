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

    def load_level(self, scene_path: str):
        """Загрузка уровня из файла.
        
        param scene_path: путь к файлу сцены
        """
        if not os.path.isabs(scene_path) and not os.path.exists(scene_path):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            scene_path = os.path.join(base_dir, scene_path)

        self.scene_manager.register_scene("main_level", scene_path)
        self.scene_manager.load_scene("main_level")
        self.player = self.scene_manager.player

    def register_scenes_folder(self, folder_path: str = "scenes"):
        """Регистрирует все сцены из указанной папки.
        
        param folder_path: путь к папке с сценами
        """
        self.scene_manager.register_directory(folder_path)

    def switch_level(self, scene_name: str):
        """Переключает игру на другую зарегистрированную сцену.
        
        param scene_name: имя зарегистрированной сцены

        
        """
        self.scene_manager.load_scene(scene_name)
        self.player = self.scene_manager.player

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

        active_config = self.scene_manager.current_scene
        if active_config is None:
            raise RuntimeError("Сцена не загружена")

        _, world_h = self.scene_manager.get_world_bounds()
        self.renderer.setup_viewport(self.window.width, self.window.height)

        while not self.window.should_close():
            current_time = glfw.get_time()
            dt = min(current_time - self.last_time, 0.05)
            self.last_time = current_time

            self.window.poll_events()
            self._handle_engine_hotkeys()

            if self.player:
                self.player.handle_input(self.window._window)

                if self.player.y + self.player.scaled_height < float(world_h):
                    self.player.is_grounded = False

                self.player.update(dt, floor_y=float(world_h))
                self.player.update(dt, floor_y=float(world_h))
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

            if active_config:
                self.renderer.render_grid(active_config.grid, active_config.rows, active_config.cols)

            self.renderer.render_entities()

            self.window.swap_buffers()

        glfw.terminate()