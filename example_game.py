from engine import GameApp

def main():
    app = GameApp()

    app.load_level("scenes/scene.txt")

    app.run()


if __name__ == "__main__":
    main()