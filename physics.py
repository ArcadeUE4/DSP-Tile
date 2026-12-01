class PhysicsSystem:
    """Обработчик AABB-коллизий и логирования между сущностями"""

    def __init__(self, log_collisions: bool = True):
        self.log_collisions = log_collisions
        self._active_contacts: dict[tuple[int, int], str] = {}

    @staticmethod
    def check_aabb(bounds_a: tuple[float, float, float, float], bounds_b: tuple[float, float, float, float]) -> bool:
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
        """
        Проверяет столкновения игрока со всеми активными объектами сцены,
        выталкивает из твёрдых препятствий и пишет события касания в лог.
        
        param player: объект игрока
        param entities: список всех сущностей сцены
        
        """
        if not player or not player.is_processing:
            return

        current_frame_contacts: dict[tuple[int, int], str] = {}

        for idx, other in enumerate(entities):
            if other is player or not getattr(other, "is_processing", True):
                continue

            pair_key = (id(player), id(other))
            p_bounds = player.get_bounds()
            o_bounds = other.get_bounds()

            if self.check_aabb(p_bounds, o_bounds):
                side = self._resolve_overlap(player, other)
                current_frame_contacts[pair_key] = side

                if self.log_collisions and self._active_contacts.get(pair_key) != side:
                    obj_label = f"{other.entity_type}#{idx}"
                    print(f"[COLLISION] Объект 'player' касается '{obj_label}' (сторона: {side})")
            else:
                if self.log_collisions and pair_key in self._active_contacts:
                    obj_label = f"{other.entity_type}#{idx}"
                    print(f"[COLLISION] Объект 'player' перестал касаться '{obj_label}'")

        self._active_contacts = current_frame_contacts

    def _resolve_overlap(self, player, obstacle) -> str:
        """Вычисляет минимальное проникновение по осям X/Y и корректирует позицию игрока."""
        px, py, pw, ph = player.get_bounds()
        ox, oy, ow, oh = obstacle.get_bounds()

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