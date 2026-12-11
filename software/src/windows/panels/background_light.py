import dearpygui.dearpygui as dpg
from loguru import logger

from core.window_base import WindowBase
from config import fonts
from config.config import config


class Background_light_window(WindowBase):
    """
    Actinic (background) light intensity control panel.

    Provides a slider and a fine-adjust float input that stay in sync.
    The light must be toggled ON before intensity changes are sent to the
    ADC. Each change is also published on the bus as
    ``background_light_changed`` so the acquisition worker can pick it up.
    """

    def __init__(
        self,
        label="Actinic Light",
        pos=None,
        width=None,
        height=None,
        uuid=None,
        visible=True,
        state=None,
        bus=None,
    ):
        super().__init__(label=label, uuid=uuid, visible=visible)

        self.state = state
        self.bus = bus

        self.pos = pos
        self.width = width
        self.height = height

        self._light_on = False

        if bus:
            bus.subscribe("hardware_mode_changing", self._on_hardware_mode_changing)

        self._buildui()

    def _on_hardware_mode_changing(self, **_):
        # Called while config still names the old hardware, so toggling off
        # sends 0 to the device that actually has the light on.
        if self._light_on:
            self._toggle()

    # ------------------------------------------------------------------
    # Tag helper
    # ------------------------------------------------------------------
    def _t(self, name):
        return f"bl_{name}_{self.UUID}"

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _buildui(self):
        with dpg.child_window(
            label=self.label,
            width=self.width,
            height=self.height,
            pos=self.pos,
            tag=self.winID,
            show=self.visible,
            border=True,
        ):
            dpg.add_text("Background light")
            dpg.add_separator()
            dpg.add_spacer(height=6)

            # ── Intensity slider ─────────────────────────────────────
            with dpg.table(header_row=False, borders_innerV=False):
                dpg.add_table_column(width_fixed=True, init_width_or_weight=120)
                dpg.add_table_column(width_stretch=True)
                dpg.add_table_column(width_fixed=True, init_width_or_weight=40)

                with dpg.table_row():
                    dpg.add_text("Intensity")
                    dpg.add_slider_float(
                        tag=self._t("slider"),
                        default_value=100.0,
                        min_value=0.0,
                        max_value=100.0,
                        width=-1,
                        callback=self._on_slider,
                        format="%.1f",
                    )
                    dpg.add_text("%")

                with dpg.table_row():
                    dpg.add_text("Fine adjust")
                    dpg.add_input_float(
                        tag=self._t("input"),
                        default_value=100.0,
                        min_value=0.0,
                        max_value=100.0,
                        min_clamped=True,
                        max_clamped=True,
                        step=0.1,
                        width=-1,
                        callback=self._on_input,
                        format="%.1f",
                    )
                    dpg.add_text("%")

            dpg.add_spacer(height=8)

            # ── Toggle button ────────────────────────────────────────
            dpg.add_button(
                tag=self._t("toggle"),
                label="Turn ON",
                width=-1,
                height=40,
                callback=self._toggle,
            )

            dpg.add_spacer(height=4)
            dpg.add_text("OFF", tag=self._t("status"), color=(180, 180, 180))

        if fonts.large():
            dpg.bind_item_font(self.winID, fonts.large())

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------
    def _on_slider(self, sender=None, app_data=None, user_data=None):
        val = dpg.get_value(self._t("slider"))
        dpg.set_value(self._t("input"), val)
        if self._light_on:
            self._send(val)

    def _on_input(self, sender=None, app_data=None, user_data=None):
        val = dpg.get_value(self._t("input"))
        dpg.set_value(self._t("slider"), val)
        if self._light_on:
            self._send(val)

    def _toggle(self, sender=None, app_data=None, user_data=None):
        logger.debug("'Turn ON/OFF' button clicked")
        if config["General"].get("hardware", "ADC") == "ESP32":
            esp32 = self.state.get_esp32_instance()
            if not esp32 or not esp32.is_connected():
                return  # ignore toggle if ESP32 not connected
        elif (
            not self.state.get_adc_instance()
            or not self.state.get_adc_instance().is_connected()
        ):
            return  # ignore toggle if ADC not connected

        self._light_on = not self._light_on

        if self._light_on:
            dpg.set_item_label(self._t("toggle"), "Turn OFF")
            dpg.configure_item(
                self._t("status"), default_value="ON", color=(0, 220, 80)
            )
            self._send(dpg.get_value(self._t("slider")))
        else:
            dpg.set_item_label(self._t("toggle"), "Turn ON")
            dpg.configure_item(
                self._t("status"), default_value="OFF", color=(180, 180, 180)
            )
            self._send(0.0)

    # ------------------------------------------------------------------
    # Hardware
    # ------------------------------------------------------------------
    def _send(self, amplitude: float):
        if config["General"].get("hardware", "ADC") == "ESP32":
            esp32 = self.state.get_esp32_instance() if self.state else None
            if esp32 is not None and esp32.is_connected():
                esp32.set_background_light(amplitude)
        else:
            adc = self.state.get_adc_instance() if self.state else None
            if (
                adc is not None
                and adc.is_connected()
                and hasattr(adc, "set_background_light")
            ):
                adc.set_background_light(amplitude)
        if self.bus:
            self.bus.publish("background_light_changed", amplitude=amplitude)

    def input_cb(self):
        dpg.show_item(self.winID)
