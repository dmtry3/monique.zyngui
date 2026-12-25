#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# Monique Monosynth Workstation Touch Widget for Zynthian (V5 800x480)
# Built on zyngui.zynthian_widget_touch.ZynthianTouchWidget
#
# 6 workstation sections + automatic More fallback:
#   Osc | Filter | Env | LFO | Arp | EQ/FX  (+ More)
# ******************************************************************************

import math
import re

from zyngui.zynthian_widget_touch import (
    TouchSection,
    TouchSubpage,
    ZynthianTouchWidget,
    mix_hex,
    set_zctrl_norm,
    zctrl_norm,
)

MULTI_INSTANCE = True

SECTION_ACCENTS = {
    "Osc":    "#4dabf7",
    "Filter": "#ff922b",
    "Env":    "#51cf66",
    "LFO":    "#cc5de8",
    "Arp":    "#ffd43b",
    "EQ/FX":  "#ff6b6b",
    "More":   "#8b98a8",
}

FILTER_COLS = ("#ff922b", "#38d9a9", "#4dabf7")


def _norm_key(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name or "").strip().lower()).strip("_")


class zynthian_widget_monique(ZynthianTouchWidget):
    """Monique Monosynth workstation widget built on ZynthianTouchWidget."""

    MULTI_INSTANCE = True
    SHOW_ENCODER_BADGES = False
    SLIDER_CAP_STYLE = "rect"
    short_bold_cuias = ("arrow_up", "arrow_down")

    def __init__(self, parent):
        super().__init__(parent)
        self._ctrl_by_norm = {}
        self._drag_kind = None
        self._drag_payload = None
        self.pal.update({
            "bg": "#14171d",
            "panel": "#1f242e",
            "panel_hi": "#2b3240",
            "bevel": "#3e4758",
            "lcd": "#0c0f14",
            "border": "#343d4e",
            "border_hi": "#5a6880",
            "cap": "#3c4556",
            "cap_hi": "#9ca9be",
            "grid": "#1e2430",
            "track": "#13171e",
            "accent": SECTION_ACCENTS["Osc"],
            "text": "#eef3fa",
            "text_sub": "#c0cad8",
            "dim": "#8593a8",
        })
        try:
            self.widget_canvas.configure(bg=self.pal["bg"])
        except Exception:
            pass

    def font(self, size, bold=False):
        return self.fit_font("", 0, size, bold=bold)

    def on_processor_changed(self, processor):
        self._ctrl_by_norm = {}
        if not processor:
            return
        cdict = getattr(processor, "controllers_dict", None) or {}
        for sym, z in cdict.items():
            if z is None:
                continue
            for raw in (sym, getattr(z, "symbol", None), getattr(z, "name", None), getattr(z, "short_name", None)):
                if not raw:
                    continue
                nk = _norm_key(raw)
                if nk:
                    self._ctrl_by_norm.setdefault(nk, z)
                    for pref in ("moniquemonosynth_", "monique_"):
                        if nk.startswith(pref):
                            self._ctrl_by_norm.setdefault(nk[len(pref):], z)

    def _get(self, name):
        return self._ctrl_by_norm.get(_norm_key(name))

    def _norm(self, name, default=0.0):
        z = self._get(name)
        return zctrl_norm(z) if z is not None else default

    def _sub(self, title, names):
        ctrls = [self._get(n) for n in names if self._get(n) is not None]
        return TouchSubpage(title, ctrls[:4]) if ctrls else None

    def build_sections(self):
        if not self._ctrl_by_norm and self.processor:
            self.on_processor_changed(self.processor)

        sections = []

        # 1. OSC + FM
        osc_subs = []
        for title, names in [
            ("OSC 1", ["OSC1 Wave", "OSC1 FM Mass", "OSC1 Phase", "OSC1 KeySync"]),
            ("OSC 2", ["OSC2 Wave", "OSC2 Tune", "OSC2 FM Mass", "OSC2 Sync"]),
            ("OSC 3", ["OSC3 Wave", "OSC3 Tune", "OSC3 FM Mass", "OSC3 Sync"]),
            ("FM",    ["FM Tune", "FM Shape", "FM Swing", "FM Sync"]),
        ]:
            sp = self._sub(title, names)
            if sp:
                osc_subs.append(sp)
        if osc_subs:
            sections.append(TouchSection("Osc", SECTION_ACCENTS["Osc"], osc_subs))

        # 2. FILTER (F1, F2, F3)
        flt_subs = []
        for fi in (1, 2, 3):
            for suf, names in [
                ("Core", [f"F{fi} Cutoff", f"F{fi} Reso", f"F{fi} Dist", f"F{fi} Volume"]),
                ("Type", [f"F{fi} FilterType", f"F{fi} Pan", f"F{fi} ModMix", f"F{fi} Cutoff_MOD"]),
                ("Mix",  [f"F{fi} OSC1 Input", f"F{fi} OSC2 Input", f"F{fi} OSC3 Input", f"F{fi} Volume_MOD"]),
            ]:
                sp = self._sub(f"F{fi} {suf}", names)
                if sp:
                    flt_subs.append(sp)
        if flt_subs:
            sections.append(TouchSection("Filter", SECTION_ACCENTS["Filter"], flt_subs))

        # 3. ENV (AMP + F1..F3)
        env_subs = []
        for title, names in [
            ("AMP",    ["AMP_ENV Att", "AMP_ENV Dec", "AMP_ENV Sus", "AMP_ENV Rel"]),
            ("AMP Op", ["AMP_ENV Slope", "AMP_ENV Retrig", "MASTER Volume", "GLOB NoteGlide"]),
            ("F1 Env", ["F1 ENV Att", "F1 ENV Dec", "F1 ENV Sus", "F1 ENV Rel"]),
            ("F2 Env", ["F2 ENV Att", "F2 ENV Dec", "F2 ENV Sus", "F2 ENV Rel"]),
            ("F3 Env", ["F3 ENV Att", "F3 ENV Dec", "F3 ENV Sus", "F3 ENV Rel"]),
        ]:
            sp = self._sub(title, names)
            if sp:
                env_subs.append(sp)
        if env_subs:
            sections.append(TouchSection("Env", SECTION_ACCENTS["Env"], env_subs))

        # 4. LFO & Morph
        lfo_subs = []
        for li in (1, 2, 3):
            sp = self._sub(f"LFO {li}", [f"LFO{li} Speed", f"LFO{li} Wave", f"LFO{li} Phase", f"F{li} ModMix"])
            if sp:
                lfo_subs.append(sp)
        for grp, lbl in [("M_OSC", "M:OSC"), ("M_FLT", "M:FLT"), ("M_FX", "M:FX")]:
            sp = self._sub(lbl, [f"{grp} Speed", f"{grp} Wave", f"{grp} Phase", f"{grp} Active *meta"])
            if sp:
                lfo_subs.append(sp)
        if lfo_subs:
            sections.append(TouchSection("LFO", SECTION_ACCENTS["LFO"], lfo_subs))

        # 5. ARP & Global
        arp_subs = []
        for title, names in [
            ("Arp",    ["ARP Active", "ARP Shuffle", "ARP StepBind", "ARP SpeedMulti"]),
            ("Global", ["MASTER Volume", "GLOB NoteGlide", "GLOB VeloGlide", "GLOB OctaveOff"]),
        ]:
            sp = self._sub(title, names)
            if sp:
                arp_subs.append(sp)
        if arp_subs:
            sections.append(TouchSection("Arp", SECTION_ACCENTS["Arp"], arp_subs))

        # 6. EQ / FX
        fx_subs = []
        for title, names in [
            ("EQ 1-4",  ["EQ1 Gain", "EQ2 Gain", "EQ3 Gain", "EQ4 Gain"]),
            ("EQ 5-7",  ["EQ5 Gain", "EQ6 Gain", "EQ7 Gain", "EQ All Mix"]),
            ("Dist/Ch", ["FX Dist", "FX Chorus", "FX ChorusPan", "FX All Mix"]),
            ("Delay",   ["FX DelayFBack", "FX DelayReflex", "FX DelayPan", "FX All Mix"]),
            ("Reverb",  ["FX ReverbWet", "FX ReverbRoom", "FX ReverbWidth", "FX ReverbPan"]),
        ]:
            sp = self._sub(title, names)
            if sp:
                fx_subs.append(sp)
        if fx_subs:
            sections.append(TouchSection("EQ/FX", SECTION_ACCENTS["EQ/FX"], fx_subs))

        if not sections and self._ctrl_by_norm:
            all_c = list(self._ctrl_by_norm.values())[:12]
            sections.append(TouchSection("Main", SECTION_ACCENTS["Osc"], [TouchSubpage("Main", all_c[:4])]))
        return sections

    def state_snapshot(self):
        sec_idx = self.active_section_idx
        sub_idx = self.active_subpage_idx
        watched = []
        if 0 <= sec_idx < len(self._sections):
            sec = self._sections[sec_idx]
            if 0 <= sub_idx < len(sec.subpages):
                for z in sec.subpages[sub_idx].controls:
                    watched.append((getattr(z, "symbol", ""), round(zctrl_norm(z), 4)))
        for k in ("F1 Cutoff", "F1 Reso", "F2 Cutoff", "F2 Reso", "F3 Cutoff", "F3 Reso"):
            z = self._get(k)
            if z is not None:
                watched.append((k, round(zctrl_norm(z), 4)))
        return (sec_idx, sub_idx, self.width, self.height, tuple(watched))

    def draw_custom_body(self, rx0, ry0, rx1, ry1):
        c = self.widget_canvas
        if not self._sections or self.active_section_idx >= len(self._sections):
            return
        section = self._sections[self.active_section_idx]
        if not section.subpages or self.active_subpage_idx >= len(section.subpages):
            return
        subpage = section.subpages[self.active_subpage_idx]
        w, h = rx1 - rx0, ry1 - ry0
        if w < 90 or h < 70:
            return
        accent = section.accent or self.pal["accent"]
        pad = max(4, int(min(w, h) * 0.02))
        body_y0 = ry0 + pad

        if len(section.subpages) > 1 and (ry1 - body_y0) > 100:
            sb_h = max(20, min(25, int(h * 0.09)))
            self.draw_subpage_bar(rx0 + pad, body_y0, rx1 - pad, body_y0 + sb_h)
            body_y0 += sb_h + pad

        body_h = ry1 - pad - body_y0
        if body_h < 48:
            return
        viz_h = max(52, int(body_h * 0.46))
        vx0, vy0, vx1, vy1 = rx0 + pad, body_y0, rx1 - pad, body_y0 + viz_h
        self.draw_rounded_rect(vx0, vy0, vx1, vy1, radius=8, fill=self.pal["lcd"], outline=self.pal["border"])

        st = section.title
        if st == "Filter":
            self._draw_filter_graph(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title)
        elif st == "EQ/FX" and subpage.title.startswith("EQ"):
            self._draw_eq_bars(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, accent)
        elif st == "Env":
            self._draw_env_graph(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title, accent)
        else:
            self._draw_wave_scope(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, st, subpage.title, accent)

        cy0, cy1 = vy1 + pad, ry1 - pad
        if cy1 - cy0 >= 32 and subpage.controls:
            self.draw_control_grid(rx0 + pad, cy0, rx1 - pad, cy1, zctrls=subpage.controls, accent=accent)

    def _draw_filter_graph(self, c, x0, y0, x1, y1, sub_title):
        w, h = x1 - x0, y1 - y0
        c.create_line(x0, y0 + h * 0.54, x1, y0 + h * 0.54, fill=self.pal["grid"], width=1)
        cur_f = 1
        for fi in (1, 2, 3):
            if sub_title.startswith(f"F{fi}"):
                cur_f = fi
        for fi in (1, 2, 3):
            cut = self._norm(f"F{fi} Cutoff", 0.6)
            res = self._norm(f"F{fi} Reso", 0.25)
            col = FILTER_COLS[fi - 1]
            is_act = (fi == cur_f)
            pts = []
            for i in range(41):
                t = i / 40.0
                slope = 1.0 / (1.0 + math.exp((t - cut) * 14.0))
                peak = res * 0.62 * math.exp(-((t - cut) / 0.065) ** 2)
                g = max(0.04, min(1.0, slope * 0.68 + peak))
                pts.extend([x0 + t * w, y1 - 4 - g * (h - 10)])
            c.create_line(*pts, fill=col if is_act else mix_hex(self.pal["lcd"], col, 0.42), width=2 if is_act else 1, smooth=True)
            if is_act:
                hx, hy = x0 + cut * w, y1 - 4 - min(1.0, 0.34 + res * 0.62) * (h - 10)
                c.create_oval(hx - 6, hy - 6, hx + 6, hy + 6, fill=col, outline="#ffffff", width=1)
                self.add_hitbox(x0, y0, x1, y1, "mq_flt_xy", (fi, x0, y0, x1, y1))

    def _draw_eq_bars(self, c, x0, y0, x1, y1, accent):
        w, h = x1 - x0, y1 - y0
        gap = 5
        bw = max(10, (w - gap * 8) / 7.0)
        mid_y = y0 + (h - 10) * 0.5
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)
        for bi in range(1, 8):
            val = self._norm(f"EQ{bi} Gain", 0.5)
            bx0 = x0 + gap + (bi - 1) * (bw + gap)
            bx1 = bx0 + bw
            by = y0 + 10 + (1.0 - val) * (h - 24)
            c.create_rectangle(bx0, min(mid_y, by), bx1, max(mid_y, by), fill=accent, outline="")
            c.create_text((bx0 + bx1) * 0.5, y1 - 5, text=f"B{bi}", fill=self.pal["dim"], font=self.font(8, bold=True))

    def _draw_env_graph(self, c, x0, y0, x1, y1, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        pref = "AMP_ENV" if sub_title.startswith("AMP") else f"{sub_title[:2]} ENV"
        a, d, s, r = self._norm(f"{pref} Att", 0.1), self._norm(f"{pref} Dec", 0.3), self._norm(f"{pref} Sus", 0.7), self._norm(f"{pref} Rel", 0.25)
        xa = x0 + w * (0.04 + a * 0.26)
        xd = xa + w * (0.06 + d * 0.28)
        xs = xd + w * 0.18
        xr = min(x1 - 4, xs + w * (0.06 + r * 0.22))
        yt, yb = y0 + 14, y1 - 4
        ys = yb - s * (yb - yt)
        pts = [x0 + 4, yb, xa, yt, xd, ys, xs, ys, xr, yb]
        c.create_polygon(*pts, fill=mix_hex(self.pal["lcd"], accent, 0.28), outline="")
        c.create_line(*pts, fill=accent, width=2)
        c.create_text(x0 + 4, y0 + 2, text=f"Monique · {pref}", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def _draw_wave_scope(self, c, x0, y0, x1, y1, sec_title, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        mid_y = y0 + h * 0.52
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)
        wv = self._norm("OSC1 Wave", 0.3)
        pts = []
        for i in range(49):
            t = i / 48.0
            ph = t * 2.0 * math.pi
            y = math.sin(ph) * (1.0 - wv * 0.5) + 0.5 * wv * (1.0 if math.sin(ph) >= 0 else -1.0)
            pts.extend([x0 + t * w, mid_y - y * (h * 0.38)])
        c.create_line(*pts, fill=accent, width=2, smooth=True)
        c.create_text(x0 + 4, y0 + 2, text=f"Monique · {sec_title}: {sub_title}", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def on_custom_press(self, kind, payload, event):
        if kind == "mq_flt_xy":
            self._drag_kind = kind
            self._drag_payload = payload
            self._apply_flt_xy(payload, event.x, event.y)
            return True
        return False

    def on_custom_drag(self, event):
        if self._drag_kind == "mq_flt_xy" and self._drag_payload is not None:
            self._apply_flt_xy(self._drag_payload, event.x, event.y)
            return True
        return False

    def on_custom_release(self, event):
        self._drag_kind = None
        self._drag_payload = None
        return False

    def _apply_flt_xy(self, payload, x, y):
        fi, x0, y0, x1, y1 = payload
        nx = max(0.0, min(1.0, (x - x0) / max(1.0, x1 - x0)))
        ny = max(0.0, min(1.0, 1.0 - (y - y0) / max(1.0, y1 - y0)))
        zc = self._get(f"F{fi} Cutoff")
        zr = self._get(f"F{fi} Reso")
        if zc is not None:
            set_zctrl_norm(zc, nx)
        if zr is not None:
            set_zctrl_norm(zr, ny)
