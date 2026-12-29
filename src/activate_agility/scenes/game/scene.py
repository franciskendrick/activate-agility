"""Active gameplay scene."""

from __future__ import annotations

import time

import pygame

from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition
from activate_agility.scenes.game.countdown import Countdown
from activate_agility.scenes.game.hud import CounterDisplay, PlayerGauge, SpecialColorIdentifier
from activate_agility.scenes.game.tiles import TileGrid


class GameScene(Scene):
    """Runs active gameplay rounds, scoring, win/loss flow, and HUD rendering."""

    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)
        self.overlay = pygame.Surface(ctx.metrics.virtual_rect.size, pygame.SRCALPHA)
        self.rect = self.overlay.get_rect()

        self.tiles = TileGrid(ctx.assets)
        self.special_color_identifier = SpecialColorIdentifier(
            ctx.assets, self.tiles.special_tile_color
        )
        self.player_gauge = PlayerGauge(ctx.assets, ctx.player.maximum_stats)
        self.countdown = Countdown(ctx.assets, ctx.font)
        self.score = CounterDisplay(
            ctx.assets,
            ctx.font,
            image_path="images/scenes/game/score.png",
            config_key="score_positions",
            initial_value=0,
        )
        self.highscore = CounterDisplay(
            ctx.assets,
            ctx.font,
            image_path="images/scenes/game/highscore.png",
            config_key="highscore_positions",
            initial_value=ctx.status.highscore,
        )

        self.start_of_session = time.perf_counter()
        self.end_of_round: float | None = None
        self._paused_at: float | None = None
        self.lost_sound_played = False
        self.win_sound_played = False
        self.ability_ready_played = False

    @property
    def highscore_value(self) -> int:
        return self.highscore.value

    def on_enter(self, transition: SceneTransition) -> None:
        if transition.reset_game:
            self.init_new_game()
        elif transition.resume_game:
            self.resume_timers()

    def init_new_game(self) -> None:
        """Reset player, score, tiles, audio flags, and timers for a new run."""
        self.ctx.player.reset_for_new_game()
        self.tiles.reset()
        self.special_color_identifier.reset(self.tiles.special_tile_color)
        self.countdown.reset()
        self.score.value = 0

        self.lost_sound_played = False
        self.win_sound_played = False
        self.ability_ready_played = False
        self.ctx.countdown_audio.reset_played()

        now = time.perf_counter()
        self.start_of_session = now
        self.end_of_round = None
        self._paused_at = None
        self._set_start_times(now)

    def restart_round(self) -> None:
        """Advance to the next round while keeping player health, mana, and score."""
        self.tiles.reset()
        self.special_color_identifier.reset(self.tiles.special_tile_color)
        self.countdown.reset()

        self.lost_sound_played = False
        self.win_sound_played = False
        if self.ctx.player.stats["mana"] < self.ctx.player.maximum_stats["mana"]:
            self.ability_ready_played = False

        self.ctx.countdown_audio.reset_played()
        self.ctx.player.init_teleportation()
        self.ctx.player.init_winning_state()

        self.end_of_round = None
        self._paused_at = None
        self._set_start_times(time.perf_counter())

    def pause_timers(self) -> None:
        """Record the timestamp when gameplay was paused (idempotent)."""
        if self._paused_at is None:
            self._paused_at = time.perf_counter()

    def resume_timers(self) -> None:
        """Shift active round timers forward by the exact duration spent paused."""
        if self._paused_at is None:
            return
        paused_duration = max(0.0, time.perf_counter() - self._paused_at)
        self._paused_at = None
        self.countdown.shift_time(paused_duration)
        self.special_color_identifier.shift_time(paused_duration)
        if self.end_of_round is not None:
            self.end_of_round += paused_duration

    def restart_round_timer(self) -> None:
        self._set_start_times(time.perf_counter())

    def _set_start_times(self, start_time: float) -> None:
        self.countdown.set_start_time(start_time)
        self.special_color_identifier.set_start_time(start_time)

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.ctx.sound.play_pause()
            return SceneTransition(target=SceneId.PAUSED, origin=SceneId.GAME)

        self.ctx.player.teleport(event)
        return None

    def update(self) -> SceneTransition | None:
        player = self.ctx.player

        player.update(
            self.tiles.special_tile_rects,
            self.countdown.time_remaining,
            self.ctx.sound,
        )
        if (
            player.stats["mana"] == player.maximum_stats["mana"]
            and not self.ability_ready_played
        ):
            self.ability_ready_played = True
            self.ctx.sound.play_abilityready()

        self.player_gauge.update(player.stats)
        self.special_color_identifier.update(self.ctx.color_audio)
        self.countdown.update(self.ctx.countdown_audio)

        self.ctx.cursors.update_basic()
        self.ctx.cursors.transition.update(player)

        if self.countdown.time_remaining == 0:
            if player.on_special_tile:
                self._handle_win()
            else:
                transition = self._handle_loss()
                if transition is not None:
                    return transition

            if self.end_of_round is not None and (time.perf_counter() - self.end_of_round) >= 1.0:
                self.restart_round()

        return None

    def _handle_win(self) -> None:
        self.tiles.apply_win_state()
        if not self.win_sound_played:
            self.ctx.sound.play_win()
            self.win_sound_played = True

        if self.end_of_round is None:
            self.end_of_round = time.perf_counter()
            player = self.ctx.player
            if player.stats["mana"] < player.maximum_stats["mana"]:
                player.stats["mana"] += 1

            self.score.value += 1
            if self.score.value > self.highscore.value:
                self.highscore.value = self.score.value
                self.ctx.status.highscore = self.highscore.value

    def _handle_loss(self) -> SceneTransition | None:
        self.tiles.step_loss_dissipation(self.ctx.metrics.delta_time)
        if not self.lost_sound_played:
            self.ctx.sound.play_lost()
            self.lost_sound_played = True

        if self.tiles.dissipated and self.end_of_round is None:
            self.end_of_round = time.perf_counter()
            player = self.ctx.player
            player.stats["health"] -= 1
            player.stats["mana"] = 0

            if player.stats["health"] <= 0:
                self.ctx.sound.play_gameover()
                return SceneTransition(target=SceneId.GAMEOVER, origin=SceneId.GAME)
        return None

    def draw(self, display: pygame.Surface) -> None:
        self.overlay.fill((0, 0, 0, 0))
        self.tiles.draw(self.overlay)
        self.special_color_identifier.draw(self.overlay)
        self.player_gauge.draw(self.overlay)
        self.countdown.draw(self.overlay)
        self.score.draw(self.overlay)
        self.highscore.draw(self.overlay)

        display.blit(self.overlay, self.rect)
        self.ctx.player.draw(display)

    def draw_cursor(self, display: pygame.Surface) -> None:
        player = self.ctx.player
        cursors = self.ctx.cursors
        if player.stats["mana"] >= player.maximum_stats["mana"]:
            if cursors.transition.is_finished:
                cursors.crosshair.draw(display)
            else:
                cursors.transition.draw(display)
        else:
            cursors.normal.draw(display)
