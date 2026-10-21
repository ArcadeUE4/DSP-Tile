import sys
import glfw
from window import Window
from render import Renderer
from scene_manager import SceneManager
from animation import SpriteAnimation
from entity import Player


class GameApp:
    """Главный класс приложение, который управляет жизненным циклом игры."""

    def __init__(self, title: str = "Game", tile_size: int = 128, width: int = 768, height: int = 468):
        """Инициализация приложения."""
        if not glfw.init():
            print("Failed to initialize GLFW")
            sys.exit(-1)

        self.tile_size = tile_size
        self.window = Window(width, height, title=title)
        self.renderer = Renderer(tile_size=tile_size)
        self.scene_manager = SceneManager(renderer=self.renderer, tile_size=tile_size)
        self.scene_intepretator = DSLInterpretator(renderer=self.renderer, tile_size=tile_size)
        self.player: None
        self.last_time = 0.0

    def load_level(self, scene_path: str):
        """Загрузка уровня из файла.

        Args:
            scene_path (str): Путь к файлу уровня.
        """
        name = self.scene_manager.register_scene("main_level", scene_path)
        config = self.scene_manager.load_scene("main_level")


        for spawn in config.spawns:
            anim_path = spawn["anim_path"]
            anim = SpriteAnimation.load(anim_path, self.render)


            if spawn["type"] == "player":
                self._spawn_player(spawn["x"], spawn["y"])
                self.player.set_animaiton(anim)
                self.player.add_enitiy(self.player)

        if not self.player:
            self._spawn_player(100.0, 50.0)


    def run(self):
        """Запуск игрового цикла."""
        self.last_time = glfw.get_time()
        world_w, world_h = self.scene_manager.current_scene.get_world_bounds()
        active_config = self.scene_manager.current_scene
        
        while not self.window.should_close():
            current_time = glfw.get_time()
            dt = current_time - self.last_time
            self.last_time = current_time

            self.window.poll_events()

            if self.player:
                self.player.handle_input(self.window._window)
                self.player.update(dt, floor_y= float(world_h))
            
            self.render.begin_frame()

            if active_config:
                self.render.render_grid(active_config.grid, active_config.rows, active_config.cols)

            self.render.render_entities()
            
            self.window.swap_buffers()

        glfw.terminate()