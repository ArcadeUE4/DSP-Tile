import os
from parser import SceneConfig
from exceptions import DSLFileNotFoundError


class SceneManager:

    def __init__(self, render, tile_size: int = 128):
        self.renderer = render
        self.tile_size = tile_size
        self.scenes = {}
        self.current_scene: SceneConfig | None = None
        self.current_scene_name: str | None = None 

    def register_scene(self, name: str, file_path: str):
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)
        self.scenes[name] = file_path

    def register_directory(self, directory: str = "scenes"):
        """"""
        if not os.path.exists(directory):
            return

        for filename in os.listdir(directory):
            if filename.endswith(".txt"):
                scene_name = os.path.splitext(filename)[0]
                full_path = os.path.join(directory, filename)
                self.register_scene(scene_name, full_path)

    def load_scene(self, name: str) -> SceneConfig:
        """
        Загрузка и активация сцены по имени.
        Очищает предыдущие объекты рендерера и загружает новые текстуры.
        """
        if name not in self.scenes:
            raise KeyError(f"Сцена с именем '{name}' не зарегистрирована в SceneManager.")

        file_path = self.scenes[name]
        print(f"[SceneManager] Загрузка сцены '{name}' из {file_path}...")

        
        config = SceneConfig.parse_script(file_path)

        self.renderer.clear_entities()

        self.renderer.load_tileset(config.tiles)

        win_w = config.cols * self.tile_size
        win_h = config.rows * self.tile_size
        self.renderer.setup_viewport(win_w, win_h)

        self.current_scene = config
        self.current_scene_name = name
        print(f"[SceneManager] Сцена '{name}' успешно активирована ({config.rows}x{config.cols}).")

        return config

    def get_world_bounds(self) -> tuple[int, int]:
        """Возвращает размеры текущего мира в пикселях (ширина, высота)."""
        if not self.current_scene:
            return 0, 0
        return (
            self.current_scene.cols * self.tile_size,
            self.current_scene.rows * self.tile_size,
        )
        