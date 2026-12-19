"""
Input system for keyboard handling
Ported from InputSystem.java

Steuerung: Pfeiltasten oder A / D laufen, Leertaste, Pfeil hoch oder W springen, Shift rammen -
so am Anfang; umstellen kann man es unter SETTINGS (settings.py, screens/settings_screen.py)
"""
import pygame
import settings


class InputSystem:
    """Handles keyboard input for player control"""

    def __init__(self, player, controls=None):
        self.player = player
        self.controls = controls  # Touch-Knöpfe (Smartphone), optional

    def update(self, delta):
        """Process keyboard input"""
        keys = self.controls.get_pressed() if self.controls else pygame.key.get_pressed()
        prefs = settings.current()
        shift_held = prefs.pressed(keys, "dash")

        # Handle impact freeze state
        if self.player.is_frozen():
            # During freeze, track if shift is released to cancel continuation
            if not shift_held:
                self.player.cancel_dash_continuation()
            return  # No other input during freeze

        # Check if dash should continue after impact freeze
        if self.player.can_continue_dash_after_freeze():
            if shift_held:
                self.player.continue_dash()
            else:
                self.player.cancel_dash_continuation()

        # WÄHREND DASH AKTIV: Alle Pfeiltasten-Eingaben ignorieren
        if self.player.is_ramming():
            # Nur den Dash aufrechterhalten, keine anderen Eingaben verarbeiten
            if shift_held:
                self.player.keep_ramming()
            else:
                self.player.stop_ram_if_active()
            return  # Keine weiteren Eingaben während des Dashes

        # WICHTIG: ram_blocked zurücksetzen wenn Shift losgelassen wird
        # (auch wenn nicht mehr im RAMMING state - z.B. nach Wand-Kollision)
        if not shift_held:
            self.player.clear_ram_block()

        # Horizontal movement (only when not ramming) - Pfeiltasten oder A / D (SETTINGS)
        if prefs.pressed(keys, "left"):
            self.player.move_left()
        elif prefs.pressed(keys, "right"):
            self.player.move_right()
        else:
            self.player.stop_horizontal_movement()

        # Jump (Space, Up Arrow OR W - SETTINGS)
        if prefs.pressed(keys, "jump"):
            self.player.jump()

        # Ram (Shift) - start dash
        if shift_held:
            self.player.start_ram()
