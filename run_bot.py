"""
    .venv/bin/python run_bot.py --agent follow-me --cpu-level 6
    .venv/bin/python run_bot.py --human  # human plays on port num 2
"""
import argparse
import signal
import sys

import melee

from agents import AGENTS

DEFAULT_ISO = "Super Smash Bros. Melee (USA) (En,Ja) (v1.02).iso"

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--iso", default=DEFAULT_ISO)
    p.add_argument("--dolphin-path", default=None,
                   help="Slippi Dolphin install directory. Auto-detected from Slippi Launcher if unspecified")
    p.add_argument("--agent", choices=AGENTS, default="follow-me")
    p.add_argument("--character", default="FOX", choices=[c.name for c in melee.Character])
    p.add_argument("--cpu-character", default="FOX", choices=[c.name for c in melee.Character])
    p.add_argument("--cpu-level", type=int, default=9)
    p.add_argument("--stage", default="FINAL_DESTINATION", choices=[s.name for s in melee.Stage])
    p.add_argument("--human", action="store_true",
                   help="Play port 2 yourself instead of a CPU, make sure to config before you run program "
                        )
    p.add_argument("--windowed", action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    bot_port, opponent_port = 1, 2

    console = melee.Console(
        path=args.dolphin_path,
        fullscreen=not args.windowed,
        save_replays=False,
        # only overwrite the bots control config
        copy_home_directory=args.human,
    )
    bot_controller = melee.Controller(console=console, port=bot_port)
    controllers = [bot_controller]
    cpu_controller = None
    if not args.human:
        cpu_controller = melee.Controller(console=console, port=opponent_port)
        controllers.append(cpu_controller)

    def shutdown(*_):
        console.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)

    console.run(iso_path=args.iso)
    print("Connecting to console...")
    if not console.connect():
        print("Erorr :( failed to connect to dolphin")
        sys.exit(1)
    if not all(c.connect() for c in controllers):
        print("ERROR: failed to connect controllers")
        sys.exit(1)
    print("Connected.")
    if args.human:
        print(f"You are port {opponent_port}: pick a character and start!")

    agent = AGENTS[args.agent](bot_controller, bot_port, opponent_port)
    bot_menu, cpu_menu = melee.MenuHelper(), melee.MenuHelper()
    character, cpu_character = melee.Character[args.character], melee.Character[args.cpu_character]
    stage = melee.Stage[args.stage]

    while True:
        gamestate = console.step()
        if gamestate is None:
            continue

        if gamestate.menu_state in (melee.Menu.IN_GAME, melee.Menu.SUDDEN_DEATH):
            agent.act(gamestate)
            if gamestate.frame % 60 == 0:
                me, opp = gamestate.players.get(bot_port), gamestate.players.get(opponent_port)
                if me and opp:
                    print(f"frame {gamestate.frame:6d} | bot {me.stock} stocks {me.percent:5.1f}% "
                          f"| p{opponent_port} {opp.stock} stocks {opp.percent:5.1f}%")
        else:
            bot_menu.menu_helper_simple(gamestate, bot_controller, character, stage,
                                        costume=0, autostart=False)
            if cpu_controller is not None:
                cpu_menu.menu_helper_simple(gamestate, cpu_controller, cpu_character, stage,
                                            cpu_level=args.cpu_level, costume=1, autostart=True)
        for c in controllers:
            c.flush()


if __name__ == "__main__":
    main()
