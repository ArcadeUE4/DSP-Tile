import os
from exceptions import (
    DSLFileNotFoundError,
    DSLEmptyScriptError,
    DSLSyntaxError,
    DSLDimensionMismatchError,
    DSLResourceNotFoundError,
    DSLUndefinedTileError,
)


class Tileset:
    """Представление атласа тайлов"""
    def __init__(self, name="default"):
        self.name = name
        self.tiles = {}  # {tile_id: full_texture_path}

    @staticmethod
    def load(file_path):
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)

        tileset = Tileset(name=os.path.splitext(os.path.basename(file_path))[0])
        base_dir = os.path.dirname(os.path.abspath(file_path))

        raw_lines = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for idx, line in enumerate(f, start=1):
                clean = line.strip()
                if clean and not clean.startswith('#'):
                    raw_lines.append((idx, clean))

        if not raw_lines:
            raise DSLEmptyScriptError(file_path)

        line_num, line = raw_lines[0]
        tokens = line.split()
        if tokens[0].lower() != 'tiles' or len(tokens) < 2:
            raise DSLSyntaxError(line_num, "Атлас должен начинаться с директивы 'tiles <count>'.")
        try:
            count = int(tokens[1])
        except ValueError:
            raise DSLSyntaxError(line_num, f"Количество тайлов должно быть числом: '{tokens[1]}'")

        if len(raw_lines) - 1 < count:
            raise DSLSyntaxError(line_num, f"Ожидалось описаний тайлов: {count}, найдено {len(raw_lines) - 1}")

        for i in range(1, count + 1):
            t_line_num, t_line = raw_lines[i]
            t_tokens = t_line.split()
            if len(t_tokens) < 2:
                raise DSLSyntaxError(t_line_num, "Команда 'tiles' требует указания: '<id> <path>'.")
            try:
                tile_id = int(t_tokens[0])
            except ValueError:
                raise DSLSyntaxError(t_line_num, f"ID тайла должен быть числом: '{t_tokens[0]}'")

            tile_path = t_tokens[1]
            full_path = tile_path if os.path.isabs(tile_path) else os.path.normpath(os.path.join(base_dir, tile_path))

            if not os.path.exists(full_path):
                raise DSLResourceNotFoundError(t_line_num, tile_id, full_path)

            tileset.tiles[tile_id] = full_path

        return tileset


class SceneConfig:
    def __init__(self, name="default", rows=0, cols=0, grid=None, tileset=None):
        self.name = name
        self.rows = rows
        self.cols = cols
        self.grid = grid if grid is not None else []
        self.tiles = tileset if tileset is not None else {}
        self.spawns = []

    @staticmethod
    def parse_script(file_path):
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)

        config = SceneConfig(
            name=os.path.splitext(os.path.basename(file_path))[0],
            rows=0,
            cols=0,
            grid=[],
            tileset={}
        )

        base_dir = os.path.dirname(os.path.abspath(file_path))
        raw_lines = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for idx, line in enumerate(f, start=1):
                clean_line = line.strip()
                if clean_line and not clean_line.startswith('#'):
                    raw_lines.append((idx, clean_line))

        if not raw_lines:
            raise DSLEmptyScriptError(file_path)

        i = 0
        while i < len(raw_lines):
            line_num, line = raw_lines[i]
            tokens = line.split()
            command = tokens[0].lower()

            if command == 'screen':
                if len(tokens) >= 4:
                    config.name = tokens[1]
                    r_str, c_str = tokens[2], tokens[3]
                elif len(tokens) == 3:
                    r_str, c_str = tokens[1], tokens[2]
                else:
                    raise DSLSyntaxError(line_num, "Команда Screen требует аргументы: [name] <rows> <cols>")

                try:
                    config.rows = int(r_str)
                    config.cols = int(c_str)
                except ValueError:
                    raise DSLSyntaxError(line_num, f"Размеры экрана должны быть целыми числами: '{r_str}', '{c_str}'")

                i += 1

                if i < len(raw_lines) and raw_lines[i][1].lower().startswith("tileset"):
                    ts_line_num, ts_line = raw_lines[i]
                    ts_tokens = ts_line.split()
                    if len(ts_tokens) < 2:
                        raise DSLSyntaxError(ts_line_num, "Команда 'tileset' требует указания пути: 'tileset <path>'.")

                    tileset_path = ts_tokens[1]
                    full_ts_path = tileset_path if os.path.isabs(tileset_path) else os.path.normpath(os.path.join(base_dir, tileset_path))
                    tileset_obj = Tileset.load(full_ts_path)
                    config.tiles = tileset_obj.tiles
                    i += 1

                for r in range(config.rows):
                    if i >= len(raw_lines):
                        raise DSLDimensionMismatchError(line_num, config.rows, r, is_row=True)

                    grid_line_num, grid_line = raw_lines[i]
                    row_tokens = grid_line.split()

                    if len(row_tokens) != config.cols:
                        raise DSLDimensionMismatchError(grid_line_num, config.cols, len(row_tokens), is_row=False)
                    try:
                        row_data = [int(val) for val in row_tokens]
                    except ValueError:
                        raise DSLSyntaxError(grid_line_num, "Элементы матрицы должны быть целочисленными")
                    config.grid.append(row_data)
                    i += 1
                continue

            elif command == 'tileset':
                if len(tokens) < 2:
                    raise DSLSyntaxError(line_num, "Команда 'tileset' требует указания пути: 'tileset <path>'.")
                tileset_path = tokens[1]
                full_ts_path = tileset_path if os.path.isabs(tileset_path) else os.path.normpath(os.path.join(base_dir, tileset_path))

                tileset_obj = Tileset.load(full_ts_path)
                config.tiles = tileset_obj.tiles
                i += 1
                continue

            elif command == 'spawn':
                if len(tokens) < 4:
                    raise DSLSyntaxError(
                        line_num,
                        "Команда 'spawn' требует аргументы: <object_type> <x> <y> [float_duration] [is_processing] [anim_path]"
                    )
                entity_type = tokens[1].lower()
                try:
                    sx = float(tokens[2])
                    sy = float(tokens[3])
                except ValueError:
                    raise DSLSyntaxError(line_num, f"Координаты спавна должны быть числами: '{tokens[2]}', '{tokens[3]}'")

                duration = None
                is_processing = True
                anim_rel_path = None

                if len(tokens) >= 6:
                    try:
                        duration = float(tokens[4])
                        is_processing = tokens[5].lower() in ('true', '1', 'yes')
                        if len(tokens) >= 7:
                            anim_rel_path = tokens[6]
                    except ValueError:
                        anim_rel_path = tokens[4]
                elif len(tokens) == 5:
                    try:
                        duration = float(tokens[4])
                    except ValueError:
                        anim_rel_path = tokens[4]

                if anim_rel_path is None:
                    anim_rel_path = f"../assets/animations/{entity_type}.anim"

                candidate_from_scene = os.path.normpath(os.path.join(base_dir, anim_rel_path))
                candidate_from_root = os.path.abspath(anim_rel_path)

                if os.path.isabs(anim_rel_path):
                    full_anim_path = anim_rel_path
                elif os.path.exists(candidate_from_scene):
                    full_anim_path = candidate_from_scene
                else:
                    full_anim_path = candidate_from_root

                config.spawns.append(
                    {
                        "type": entity_type,
                        "x": sx,
                        "y": sy,
                        "duration": duration,
                        "is_processing": is_processing,
                        "anim_path": full_anim_path,
                    }
                )
                i += 1
                continue

            raise DSLSyntaxError(line_num, f"Неизвестная команда или некорректная строка: '{tokens[0]}'")

        if config.rows == 0 or config.cols == 0:
            raise DSLSyntaxError(1, "Сценарий не содержит блока 'Screen'.")

        if not config.tiles:
            raise DSLSyntaxError(1, "Сценарий не содержит директивы 'tileset'.")

        for r_idx, row in enumerate(config.grid):
            for c_idx, val in enumerate(row):
                if val not in config.tiles:
                    raise DSLUndefinedTileError(val, r_idx, c_idx)

        return config


class DSLInterpreter:
    """Интерпретатор команд предметно-ориентированного языка (DSL)."""

    def __init__(self, renderer, tile_size: int = 128):
        self.renderer = renderer
        self.tile_size = tile_size

    def interpret_scene(self, config, player_class, platform_class, animation_class):
        created_entities = []
        player_instance = None

        for spawn_cmd in config.spawns:
            entity_type = spawn_cmd["type"]
            x = spawn_cmd["x"]
            y = spawn_cmd["y"]
            duration = spawn_cmd.get("duration")
            is_processing = spawn_cmd.get("is_processing", True)
            anim_path = spawn_cmd.get("anim_path")

            anim = animation_class.load(anim_path, self.renderer) if anim_path else None
            if anim and duration is not None:
                anim.frames_duration = duration

            if entity_type == "player":
                player_instance = player_class(x=x, y=y, speed=300.0, is_processing=is_processing)
                if anim:
                    player_instance.set_animation(anim)
                created_entities.append(player_instance)

            elif entity_type == "platform":
                platform = platform_class(x=x, y=y, animation=anim, is_processing=is_processing)
                created_entities.append(platform)

        return player_instance, created_entities