"""Tests for non-recursive SceneRouter transitions."""

import pygame

from activate_agility.core.engine import SceneRouter
from activate_agility.core.scene import Scene, SceneId, SceneTransition


class _DummyScene(Scene):
    def __init__(self, scene_id: SceneId) -> None:
        self.scene_id = scene_id
        self.entered_with: list[SceneTransition] = []

    def on_enter(self, transition: SceneTransition) -> None:
        self.entered_with.append(transition)

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        return None

    def update(self) -> SceneTransition | None:
        return None

    def draw(self, display: pygame.Surface) -> None:
        pass


def test_scene_router_transitions_without_recursion() -> None:
    scenes: dict[SceneId, Scene] = {sid: _DummyScene(sid) for sid in SceneId}
    router = SceneRouter(scenes, initial=SceneId.MENU)

    assert router.current_id is SceneId.MENU
    router.apply(None)
    assert router.current_id is SceneId.MENU

    sequence = [
        SceneTransition(target=SceneId.GAME, origin=SceneId.MENU, reset_game=True),
        SceneTransition(target=SceneId.PAUSED, origin=SceneId.GAME),
        SceneTransition(target=SceneId.OPTIONS, origin=SceneId.PAUSED),
        SceneTransition(target=SceneId.PAUSED, origin=SceneId.OPTIONS),
        SceneTransition(target=SceneId.GAME, origin=SceneId.PAUSED, resume_game=True),
        SceneTransition(target=SceneId.GAMEOVER, origin=SceneId.GAME),
        SceneTransition(target=SceneId.MENU, origin=SceneId.GAMEOVER, reset_game=True),
    ]
    for transition in sequence:
        router.apply(transition)
        assert router.current_id is transition.target

    options_scene = scenes[SceneId.OPTIONS]
    assert isinstance(options_scene, _DummyScene)
    assert options_scene.entered_with[-1].origin is SceneId.PAUSED


def test_scene_router_auto_pause_transition() -> None:
    scenes: dict[SceneId, Scene] = {sid: _DummyScene(sid) for sid in SceneId}
    router = SceneRouter(scenes, initial=SceneId.GAME)
    router.apply(SceneTransition(target=SceneId.PAUSED, origin=SceneId.GAME))
    assert router.current_id is SceneId.PAUSED
    paused_scene = scenes[SceneId.PAUSED]
    assert isinstance(paused_scene, _DummyScene)
    assert paused_scene.entered_with[-1].origin is SceneId.GAME
