import os
from parser import SceneConfig, DSLInterpreter
from entity import Player, Platform
from animation import SpriteAnimation
from exceptions import DSLFileNotFoundError


class SceneManager:

    def __init__(self, renderer, tile_size: int = 128):
        self.renderer = renderer
        self.tile_size = tile_size
        self.interpreter = DSLInterpreter(renderer=renderer, tile_size=tile_size)

        self.scenes: dict[str, str] = {}
        self.current_scene: SceneConfig | None = None
        self.current_scene_name: str | None = None

        self.tileset: dict = {}
        self.player_spawn: tuple[float, float] = (0.0, 0.0)
        self.player: Player | None = None
        self.entities: list = []

    def register_scene(self, name: str, file_path: str):
        """Регистрация сцены с именем и путем к файлу.
        
        param name: уникальное имя сцены
        param file_path: путь к файлу сцены 
        
        """
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)
        self.scenes[name] = file_path

    def register_directory(self, directory: str = "scenes"):
        """Автоматическая регистрация всех сцен из папки.
        
        param directory: путь к папке со сценами
        
        """
        if not os.path.isabs(directory) and not os.path.exists(directory):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            directory = os.path.join(base_dir, directory)

        if not os.path.exists(directory):
            return

        for filename in os.listdir(directory):
            if filename.endswith(".txt"):
                scene_name = os.path.splitext(filename)[0]
                full_path = os.path.join(directory, filename)
                self.register_scene(scene_name, full_path)

    def load_scene(self, name: str) -> SceneConfig:
        """Загрузка, разбор и инстанцирование всех объектов сцены.
        
        param name: имя зарегистрированной сцены
        return: объект SceneConfig с конфигурацией сцены

        """
        if name not in self.scenes:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            candidate = os.path.join(base_dir, "scenes", f"{name}.txt")
            if os.path.exists(candidate):
                self.register_scene(name, candidate)
            else:
                raise KeyError(f"Сцена с именем '{name}' не зарегистрирована (искали: {candidate})")

        file_path = self.scenes[name]
        print(f"Загрузка сцены '{name}' из {file_path}...")

        config = SceneConfig.parse_script(file_path)

        self.renderer.clear_entities()
        self.entities.clear()
        self.player = None

        self.tileset = config.tiles
        self.renderer.load_tileset(config.tiles, config.tile_uvs)

        win_w = config.cols * self.tile_size
        win_h = config.rows * self.tile_size
        self.renderer.setup_viewport(win_w, win_h)

        player_instance, created_entities = self.interpreter.interpret_scene(
            config=config,
            player_class=Player,
            platform_class=Platform,
            animation_class=SpriteAnimation,
        )

        self.player = player_instance
        if self.player:
            self.player_spawn = (self.player.x, self.player.y)

        self.entities = created_entities
        for entity in self.entities:
            self.renderer.add_entity(entity)

        self.current_scene = config
        self.current_scene_name = name
        print(f"Сцена '{name}' успешно активирована ({config.rows}x{config.cols}), объектов: {len(self.entities)}.")

        return config

    def respawn_player(self):
        """Возвращает игрока в исходную точку спавна текущей сцены."""
        if self.player:
            self.player.x, self.player.y = self.player_spawn
            self.player.vx = 0.0
            self.player.vy = 0.0

    def get_world_bounds(self) -> tuple[int, int]:
        """Возвращает размеры текущего мира в пикселях."""
        if not self.current_scene:
            return 0, 0
        return (
            self.current_scene.cols * self.tile_size,
            self.current_scene.rows * self.tile_size,
        )