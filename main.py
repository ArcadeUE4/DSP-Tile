import sys
import os

from exceptions import DSLError
from engine import GameApp


def print_banner():
    print("=" * 38)
    print("   Level Viewer")
    print("=" * 38)


TILE_SIZE = 128
SCENES_DIR = "scenes"


def select_scene_interactive() -> str:
    """Поиск папки со сценами и интерактивный выбор уровня пользователем."""
    if not os.path.exists(SCENES_DIR):
        os.makedirs(SCENES_DIR, exist_ok=True)

    files = sorted(f for f in os.listdir(SCENES_DIR) if f.endswith(".txt"))

    if not files:
        print(f"[ОШИБКА] В папке '{SCENES_DIR}' нет файлов сцен!")
        sys.exit(1)

    print("\nДоступные уровни для просмотра:")
    for idx, filename in enumerate(files, start=1):
        print(f"  [{idx}] {filename}")

    while True:
        choice = input(f"\nВыберите номер сцены (1-{len(files)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            return os.path.join(SCENES_DIR, files[int(choice) - 1])
        print("Некорректный ввод. Введите номер из списка.")


def main():
    print_banner()

    if len(sys.argv) > 1:
        script_path = sys.argv[1]
    else:
        script_path = select_scene_interactive()

    if not os.path.exists(script_path):
        print(f"[ERROR] Файл сценария '{script_path}' не найден!")
        sys.exit(1)

    try:
        viewer = GameApp(
            title=f"Level Viewer — {os.path.basename(script_path)}",
            tile_size=TILE_SIZE,
            width=768,
            height=640,
            debug=True,
        )
        viewer.load_level(script_path)

        for entity in viewer.scene_manager.entities:
            entity.is_processing = False

        print("[ERROR] Режим предпросмотра уровня: объекты зафиксированы. F1 — границы объектов, ESC — выход.")
        viewer.run()

    except DSLError as e:
        print(f"\n[DSL EEROR] {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n[EXECPTION ERROR] {e}\n")
        sys.exit(1)

    print("[INFO] Просмотр завершён.")


if __name__ == "__main__":
    main()