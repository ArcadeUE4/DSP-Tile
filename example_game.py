from engine import GameApp


def main():
    game = GameApp(title="Game", tile_size=128, width=1280, height=720, debug=True)
    game.register_scenes_folder("scenes")
    game.switch_level("village")  
    game.run()


if __name__ == "__main__":
    main()