class PhysicsSystem:
    """Обработчик AABB-коллизий и логирования между сущностями"""

    def __init__(self, log_collisions: bool = True):
        self.log_collisions = log_collisions
        self._active_contacts: set[tuple[int, int]] = set()
        self._active_tile_contacts: set[tuple[int, int]] = set()

    @staticmethod
    def check_aabb(
        bounds_a: tuple[float, float, float, float], 
        bounds_b: tuple[float, float, float, float]) -> bool:
        """Проверка пересечения двух прямоугольников.
        
        param bounds_a: (x, y, width, height) для первого прямоугольника
        param bounds_b: (x, y, width, height) для второго прямоугольника
        return: True если прямоугольники пересекаются, иначе False
        
        """
        ax, ay, aw, ah = bounds_a
        bx, by, bw, bh = bounds_b

        return (
            ax < bx + bw and
            ax + aw > bx and
            ay < by + bh and
            ay + ah > by
        )

    def resolve_player_collisions(self, player, entities: list):
        """Проверяет столкновения игрока со всеми активными объектами сцены."""
        if not player or not player.is_processing:
            return

        current_frame_contacts: set[tuple[int, int]] = set()

        for idx, other in enumerate(entities):
            if other is player or not getattr(other, "is_processing", True):
                continue

            pair_key = (id(player), id(other))
            p_bounds = player.get_bounds()
            o_bounds = other.get_bounds()

            if self.check_aabb(p_bounds, o_bounds):
                if getattr(other, "is_solid", True):
                    self._resolve_overlap(player, other)

                current_frame_contacts.add(pair_key)

                if self.log_collisions and pair_key not in self._active_contacts:
                    obj_label = f"{other.entity_type}#{idx}"
                    print(f"[COLLISION] Объект 'player' касается '{obj_label}'")
            else:
                if self.log_collisions and pair_key in self._active_contacts:
                    obj_label = f"{other.entity_type}#{idx}"
                    print(f"[COLLISION] Объект 'player' перестал касаться '{obj_label}'")

        self._active_contacts = current_frame_contacts

    def resolve_tilemap_collisions(self, player, grid: list, solid_tiles: dict[int, bool], tile_size: int):
        """Проверяет столкновения игрока с твёрдыми тайлами сетки уровня.
        
        param player: Игровой объект игрока
        param grid: 2D массив идентификаторов тайлов уровня
        param solid_tiles: Словарь, где ключ - идентификатор тайла, значение - True если тайл твёрдый
        param tile_size: Размер тайла в пикселях
        
        """
        if not player or not player.is_processing or not grid or not solid_tiles:
            return

        rows = len(grid)
        cols = len(grid[0]) if rows > 0 else 0
        if cols == 0:
            return

        px, py, pw, ph = player.get_bounds()

        col_min = max(0, int(px // tile_size))
        col_max = min(cols - 1, int((px + pw) // tile_size))
        row_min = max(0, int(py // tile_size))
        row_max = min(rows - 1, int((py + ph) // tile_size))

        current_tile_contacts: set[tuple[int, int]] = set()

        for r in range(row_min, row_max + 1):
            for c in range(col_min, col_max + 1):
                tile_id = grid[r][c]
                if not solid_tiles.get(tile_id, False):
                    continue

                tile_bounds = (float(c * tile_size), float(r * tile_size), float(tile_size), float(tile_size))
                p_bounds = player.get_bounds()

                if self.check_aabb(p_bounds, tile_bounds):
                    self._resolve_overlap_bounds(player, tile_bounds)
                    current_tile_contacts.add((r, c))

                    if self.log_collisions and (r, c) not in self._active_tile_contacts:
                        print(f"[COLLISION] Объект 'player' касается тайла {tile_id} ({r}, {c})")

        self._active_tile_contacts = current_tile_contacts

    def _resolve_overlap(self, player, obstacle) -> None:
        self._resolve_overlap_bounds(player, obstacle.get_bounds())

    def _resolve_overlap_bounds(self, player, obstacle_bounds: tuple[float, float, float, float]) -> None:
        """Вычисляет минимальное проникновение по осям X/Y и корректирует позицию игрока."""
        px, py, pw, ph = player.get_bounds()
        ox, oy, ow, oh = obstacle_bounds

        overlap_left = (px + pw) - ox
        overlap_right = (ox + ow) - px
        overlap_top = (py + ph) - oy
        overlap_bottom = (oy + oh) - py

        min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)

        if min_overlap == overlap_top and player.vy >= 0:
            player.y = oy - ph
            player.vy = 0.0
            player.is_grounded = True

        elif min_overlap == overlap_bottom and player.vy < 0:
            player.y = oy + oh
            player.vy = 0.0

        elif min_overlap == overlap_left and player.vx > 0:
            player.x = ox - pw
            player.vx = 0.0

        elif min_overlap == overlap_right and player.vx < 0:
            player.x = ox + ow
            player.vx = 0.0

    def get_overlapping_portal(self, player, entities: list):
        """Возвращает объект с цели сцены, если игрок пересекается с ним."""
        if not player or not player.is_processing:
            return None

        p_bounds = player.get_bounds()
        for other in entities:
            if other is player or not getattr(other, "is_processing", True):
                continue
            if getattr(other, "target_scene", None) and self.check_aabb(p_bounds, other.get_bounds()):
                return other
        return None