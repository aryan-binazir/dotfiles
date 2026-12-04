import { View, div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { agents, spaces, terminals, run, hc, theme, settings, props, closeOverlay, shared, checking } from "herdr";

const MARK = { ansi6: "#22a99a", ansi3: "#e3814f", ansi4: "#5b8def", ansi5: "#8b7cf6", ansi2: "#3fae6a", ansi1: "#d9649a" };

function spaceColor(t, p) {
  if (p.name === "~") return t.dim;
  const c = shared("space.colors")?.[p.id] ?? "ansi6";
  return c.startsWith("#") ? c : (MARK[c] ?? t[c]);
}

const LEADING_EMOJI = /^(?:[#*0-9]️?⃣|\p{Regional_Indicator}{2}|(?:\p{Emoji_Presentation}|(?=[\u{1F000}-\u{1FFFF}])\p{Extended_Pictographic}|\p{Extended_Pictographic}(?=️)|\p{Emoji_Modifier_Base}(?=\p{Emoji_Modifier}))️?[\p{Emoji_Modifier}\u{E0020}-\u{E007F}]*(?:‍\p{Extended_Pictographic}️?\p{Emoji_Modifier}?)*)(?![\p{Grapheme_Extend}\p{Emoji_Modifier}‍])/u;
function spaceAvatar(name) {
  return LEADING_EMOJI.exec(name)?.[0] ?? ([...name][0]?.toUpperCase() ?? "?");
}

const NORMAL = {
  j: "down", down: "down", "ctrl-n": "down",
  k: "up", up: "up", "ctrl-p": "up",
  "shift-j": "nextSpace", J: "nextSpace", "}": "nextSpace",
  "shift-k": "prevSpace", K: "prevSpace", "{": "prevSpace",
  "shift-g": "bottom", G: "bottom",
  "ctrl-d": "pageDown", "ctrl-u": "pageUp",
  enter: "go", l: "go", o: "go",
  "/": "filter", i: "filter",
  q: "close",
};
const FILTER = { "ctrl-j": "down", "ctrl-n": "down", down: "down", "ctrl-k": "up", "ctrl-p": "up", up: "up" };
const PAGE = 5;

export default class ArPicker extends View {
  init(_props, cx) {
    this.mode = "normal";
    this.pending = null;
    this.confirm = null;
    this.filter = "";
    this.at = null;
    this.scroll = 0;
    this.machines = [];
    this.input = InputState.new({ placeholder: "/ to filter tabs, spaces and agents" });
    this.input.on("change", (_e, cx) => {
      const was = this.selected()?.ctx?.id;
      this.filter = this.input.value();
      const pickable = this.pickable();
      this.at = Math.max(0, pickable.findIndex((r) => r.kind === "ctx" && r.ctx.id === was));
      cx.notify();
    });
    this.input.on("submit", () => this.go(this.selected()));
    this.input.on("focus", (_e, cx) => {
      if (this.mode === "filter") return;
      this.mode = "filter";
      this.pending = null;
      cx.notify();
    });
    this.handle = cx.focus_handle();
    this.handle.focus();
    // Herdr binds Escape to overlay.close ahead of key handlers, and reloading keys.json
    // clears bindings a mod installed, so bind it as an action on every open.
    cx.bind_keys([{ keystroke: "escape", action: "ar_picker_escape", context: "ArPicker" }]);
    if (checking()) return;
    cx.spawn(async (cx) => {
      try {
        const r = await hc(["machine", "ls", "--json"]);
        if (r.code === 0) this.machines = (JSON.parse(r.stdout).machines ?? []).filter((m) => m.state === "connected" && !m.temporary).map((m) => m.name);
      } catch {}
      cx.notify();
    });
  }

  close() {
    closeOverlay(props().overlay);
  }

  rows() {
    const f = this.filter.toLowerCase();
    const all = agents();
    const live = terminals().filter((x) => x.state === "live");
    const teamOf = (addrs) => {
      let n = 0;
      const walk = (a) => live.filter((x) => x.parent === a).forEach((k) => (n++, walk(k.address)));
      addrs.forEach(walk);
      return n;
    };
    const out = [];
    for (const w of spaces()) {
      const ctxs = w.tabs
        .map((ctx) => {
          const mine = all.filter((a) => a.tab === ctx.id);
          return { w, ctx, mine, team: teamOf(mine.map((a) => a.address)) };
        })
        .filter((c) => !f || [w.name, c.ctx.name, ...c.mine.map((a) => a.program?.name ?? "")].join(" ").toLowerCase().includes(f));
      if (!ctxs.length) continue;
      out.push({ kind: "head", w });
      for (const c of ctxs) out.push({ kind: "ctx", ...c });
    }
    const matchesOnly = f || this.mode === "filter";
    if (!matchesOnly) {
      out.push({ kind: "new" });
      out.push({ kind: "space", machine: null });
      for (const m of this.machines) out.push({ kind: "space", machine: m });
    }
    return out;
  }

  pickable(rows = this.rows()) {
    return rows.filter((r) => r.kind !== "head");
  }

  selected() {
    return this.pickable()[this.at ?? 0];
  }

  go(r) {
    if (!r) return;
    this.close();
    if (r.kind === "ctx") run("tab.select", { id: r.ctx.id });
    else if (r.kind === "new") run("tab.new");
    else if (r.kind === "space") run("space.new", { machine: r.machine ?? "" });
  }

  setMode(mode, cx) {
    this.mode = mode;
    this.pending = null;
    this.confirm = null;
    if (mode === "filter") {
      this.input.focus();
      this.at = Math.min(this.at ?? 0, Math.max(0, this.pickable().length - 1));
    } else {
      this.input.blur();
      this.handle.focus();
    }
    cx.notify();
  }

  escape(cx) {
    if (this.confirm) {
      this.confirm = null;
      cx.notify();
    } else if (this.mode === "filter") this.setMode("normal", cx);
    else this.close();
  }

  firstTabOf(pickable, w) {
    return w ? pickable.findIndex((r) => r.kind === "ctx" && r.w.id === w.id) : -1;
  }

  move(action, pickable) {
    const last = pickable.length - 1;
    const tabs = pickable.filter((r) => r.kind === "ctx");
    const groups = [...new Map(tabs.map((r) => [r.w.id, r.w])).values()];
    const sel = pickable[this.at];
    const here = sel?.kind === "ctx" ? groups.findIndex((w) => w.id === sel.w.id) : groups.length;
    const to = {
      down: () => Math.min(last, this.at + 1),
      up: () => Math.max(0, this.at - 1),
      pageDown: () => Math.min(last, this.at + PAGE),
      pageUp: () => Math.max(0, this.at - PAGE),
      top: () => 0,
      bottom: () => (tabs.length ? pickable.lastIndexOf(tabs[tabs.length - 1]) : this.at),
      nextSpace: () => this.firstTabOf(pickable, groups[here + 1]),
      prevSpace: () => this.firstTabOf(pickable, groups[here - 1]),
    }[action]();
    if (to >= 0) this.at = to;
    this.revealHeading = true;
  }

  normalKey(e, pickable, cx) {
    const plain = !e.modifiers.control && !e.modifiers.alt && !e.modifiers.platform;
    const key = e.keystroke;
    // X11 key repeats look like fresh presses, so a held d repeats dd: only y closes.
    const asked = this.confirm;
    this.confirm = null;
    if (asked) {
      if (key !== "y" || e.is_held) return;
      this.close();
      return run("tab.close", { id: asked.id });
    }
    if (e.is_held && (key === "g" || key === "d")) return;
    const pending = this.pending;
    this.pending = null;
    const sel = pickable[this.at];
    if (pending?.key === "g" && key === "g") return this.move("top", pickable);
    if (pending?.key === "d" && key === "d") {
      if (sel?.kind === "ctx" && sel.ctx.id === pending.tab) this.confirm = { id: sel.ctx.id, name: sel.ctx.name };
      return;
    }
    if (key === "g" || key === "d") return void (this.pending = { key, tab: sel?.ctx?.id });
    if (/^[1-9]$/.test(key)) {
      const w = spaces().find((s) => s.index === Number(key));
      const to = this.firstTabOf(pickable, w);
      if (to >= 0) this.at = to;
      this.revealHeading = true;
      return;
    }
    const action = NORMAL[key] ?? (plain ? NORMAL[e.key_char] : undefined);
    if (action === "go") return this.go(pickable[this.at]);
    if (action === "filter") return this.setMode("filter", cx);
    if (action === "close") return this.close();
    if (action) this.move(action, pickable);
  }

  glyph(t, st) {
    if (st === "working") return svg("mods/workspace-chrome/spinner.svg").size(12).flex_none().text_color(t.working).spin(900);
    return div().w(12).flex_none().text_color(t[st] ?? t.dim).child(st === "idle" ? "○" : st ? "●" : "·");
  }

  render() {
    const t = theme();
    const rows = this.rows();
    const pickable = this.pickable(rows);
    if (this.at === null) this.at = Math.max(0, pickable.findIndex((r) => r.kind === "ctx" && r.w.active && r.ctx.active));
    this.at = Math.max(0, Math.min(this.at, pickable.length - 1));
    const sel = pickable[this.at];
    const filtering = this.mode === "filter";
    const H = { head: 29, new: 36, ctx: 32, space: 32 };
    const tops = [];
    let y = 0;
    rows.forEach((r) => { tops.push(y); y += H[r.kind] ?? 32; });
    const total = y;
    const height = Math.min(320, this.listHeight ?? 320);
    const fixed = total > height;
    const maxScroll = Math.max(0, total - height);
    this.scroll = Math.max(0, Math.min(this.scroll, maxScroll));
    const si = rows.indexOf(sel);
    if (si >= 0) {
      const from = this.revealHeading && rows[si - 1]?.kind === "head" ? si - 1 : si;
      this.revealHeading = false;
      if (tops[from] < this.scroll) this.scroll = tops[from];
      if (tops[si] + (H[sel.kind] ?? 32) > this.scroll + height) this.scroll = tops[si] + (H[sel.kind] ?? 32) - height;
    }
    const place = (el, i) =>
      fixed
        ? el.absolute().left(0).right(0).top(tops[i] - this.scroll).bottom(height - (tops[i] + (H[rows[i].kind] ?? 32) - this.scroll))
        : el;
    const visible = (i) => !fixed || (tops[i] + (H[rows[i].kind] ?? 32) > this.scroll && tops[i] < this.scroll + height);

    const row = (r) => {
      if (r.kind === "head") {
        return h_flex()
          .px(10)
          .pt(10)
          .pb(3)
          .gap(8)
          .items_center()
          .text_size(11)
          .font_semibold()
          .text_color(t.dim)
          .child(div().w(12).text_color(t.muted).child(r.w.index <= 9 ? String(r.w.index) : ""))
          .child(h_flex().size(18).rounded(5).bg(spaceColor(t, r.w)).items_center().justify_center().text_size(10.5).font_bold().text_color("#ffffff").child(spaceAvatar(r.w.name)))
          .child(r.w.name);
      }
      const on = r === sel;
      if (r.kind === "new" || r.kind === "space") {
        const label = r.kind === "new" ? "new tab" : r.machine ? `new space on ${r.machine}` : "new space";
        return h_flex()
          .id(r.kind === "new" ? "pk-new" : `pk-space-${r.machine ?? "here"}`)
          .mx(4)
          .when(r.kind === "new", (el) => el.mt(4))
          .px(10)
          .h(32)
          .items_center()
          .rounded(7)
          .gap(8)
          .text_color(t.muted)
          .cursor_pointer()
          .when(on, (el) => el.bg(t.hover))
          .on_click(() => this.go(r))
          .child(div().w(12).child("+"))
          .child(label);
      }
      const who = r.mine.map((a) => a.program?.name ?? "agent").join(" · ");
      const here = r.w.active && r.ctx.active;
      return h_flex()
        .id(`pk-${r.ctx.id}`)
        .mx(4)
        .px(10)
        .h(32)
        .rounded(7)
        .gap(10)
        .items_center()
        .cursor_pointer()
        .when(on, (el) => el.bg(t.hover))
        .on_click(() => this.go(r))
        .child(this.glyph(t, r.ctx.status))
        .child(div().flex_1().truncate().text_color(t.foreground).when(here, (d) => d.font_semibold()).child(r.ctx.name))
        .when(r.ctx.status === "blocked", (el) => el.child(div().text_size(11).text_color(t.blocked).child("needs you")))
        .when(r.ctx.status === "done", (el) => el.child(div().text_size(11).text_color(t.done).child("finished")))
        .child(div().text_size(11).text_color(t.dim).child(who + (r.team ? `  +${r.team}` : "")));
    };

    const hint = filtering
      ? "type to filter · ctrl-j/k move · enter go · esc normal"
      : "j/k move · J/K space · 1-9 space · gg/G · enter go · / filter · dd close tab · q quit";
    const asking = this.confirm ? `Close ${this.confirm.name}? y closes it, any other key keeps it` : null;

    return v_flex()
      .id("ar-picker")
      .key_context("ArPicker")
      .on_action("ar_picker_escape", (_e, cx) => this.escape(cx))
      .track_focus(this.handle)
      .w_full()
      .min_h(0)
      .p(18)
      .gap(10)
      .bg(t.popover)
      .text_size(13)
      .on_key_down((e, cx) => {
        if (filtering) {
          const action = FILTER[e.keystroke];
          if (!action) return;
          this.move(action, pickable);
        } else this.normalKey(e, pickable, cx);
        cx.stop_propagation();
        cx.notify();
      })
      .child(
        h_flex().items_center().gap(8)
          .child(div().flex_1().text_size(15).font_semibold().text_color(t.foreground).child("Go to…"))
          .child(div().px(6).py(2).rounded(5).text_size(11).font_semibold().text_color(filtering ? t.accent : t.dim).child(filtering ? "FILTER" : "NORMAL")),
      )
      .child(
        h_flex().h(36).flex_none().px(10).gap(8).items_center().rounded(9).border_1().border_color(filtering ? t.accent : t.border).bg(t.background)
          .child(svg("mods/workspace-chrome/search.svg").size(15).text_color(t.dim))
          .child(Input.new(this.input).flex_1().h_full().text_size(12.8).text_color(t.foreground)),
      )
      .child(
        v_flex()
          .id("pk-list")
          .on_size_change((size, cx) => {
            this.listHeight = size.height / settings().zoom;
            cx.notify();
          })
          .h(Math.min(320, Math.max(total, 32)))
          .min_h(0)
          .when(!pickable.length, (el) => el.child(div().px(14).py(8).text_color(t.dim).child("No match")))
          .when(fixed, (el) =>
            el.overflow_hidden().on_scroll_wheel((e, cx) => {
              this.scroll = Math.max(0, Math.min(this.scroll - e.delta.y, maxScroll));
              while (this.at < pickable.length - 1 && tops[rows.indexOf(pickable[this.at])] < this.scroll) this.at++;
              while (this.at > 0 && tops[rows.indexOf(pickable[this.at])] + (H[pickable[this.at].kind] ?? 32) > this.scroll + height) this.at--;
              cx.notify();
            }))
          .children(rows.map((r, i) => (visible(i) ? place(row(r), i) : null)).filter(Boolean)),
      )
      .child(div().text_size(11).text_color(asking ? t.blocked : t.dim).child(asking ?? hint));
  }
}
