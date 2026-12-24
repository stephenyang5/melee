"""Agents map GameState to controller inputs per frame.
Anything implementing act can be plugged into run_bot.py, hopefully some learned policies soon!
"""
import random

import melee
from melee import Button, GameState, PlayerState


class Agent:
    def __init__(self, controller: melee.Controller, port: int, opponent_port: int):
        self.controller = controller
        self.port = port
        self.opponent_port = opponent_port

    def me(self, gamestate: GameState) -> PlayerState:
        return gamestate.players[self.port]

    def opponent(self, gamestate: GameState) -> PlayerState:
        return gamestate.players[self.opponent_port]

    def act(self, gamestate: GameState) -> None:
        raise NotImplementedError


class RandomAgent(Agent):
    """Mashes randomly, holding each for a few frames."""

    BUTTONS = [Button.BUTTON_A, Button.BUTTON_B, Button.BUTTON_X, Button.BUTTON_Z, Button.BUTTON_R, None]

    def __init__(self, *args, hold_frames: int = 6, **kwargs):
        super().__init__(*args, **kwargs)
        self.hold_frames = hold_frames
        self.frames_left = 0

    def act(self, gamestate: GameState) -> None:
        if self.frames_left > 0:
            self.frames_left -= 1
            return
        self.frames_left = self.hold_frames
        self.controller.release_all()
        self.controller.tilt_analog(Button.BUTTON_MAIN, random.random(), random.random())
        button = random.choice(self.BUTTONS)
        if button is not None:
            self.controller.press_button(button)


class FollowMeAgent(Agent):
    """Walks toward the opponent and jabs at proximity"""

    def act(self, gamestate: GameState) -> None:
        me, opp = self.me(gamestate), self.opponent(gamestate)
        dx = opp.position.x - me.position.x

        if abs(dx) < 12 and gamestate.frame % 4 < 2:
            self.controller.release_all()
            self.controller.press_button(Button.BUTTON_A)
        else:
            self.controller.release_button(Button.BUTTON_A)
            self.controller.tilt_analog(Button.BUTTON_MAIN, 1.0 if dx > 0 else 0.0, 0.5)


AGENTS = {
    "random": RandomAgent,
    "follow-me": FollowMeAgent,
}