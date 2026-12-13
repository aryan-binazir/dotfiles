// tmux-style prefix. keys.json binds ctrl-b to mod.open:ar-prefix; the next
// key runs its command from KEYS (the TUI config.toml's prefix+ bindings).
// Four keys stay open as modes: r resizes until another key, x and u ask first,
// [ is copy mode (copy.js).

import { View } from "gpui-kit";
import { h_flex } from "gpui-base";
import { CopyMode } from "./copy.js";
import { review, sendReview, upload, reveal } from "./hunk.js";
import { run, hc, home, props, shared, closeOverlay, openOverlay, focused, panes, agents, terminals, notify, theme } from "herdr";

const cmd = (name, args = {}) => () => run(name, args);
const go = (direction) => cmd("pane.go", { direction });
const worktree = (action, size) => () => {
  const space = focused()?.space;
  if (space) openOverlay({ mod: "worktree", kind: "dialog", ...size, props: { space, action } });
};
const cyclePane = (by) => () => {
  const inTab = panes().filter((p) => p.tab === focused()?.tab);
  const next = inTab[(inTab.findIndex((p) => p.focused) + by + inTab.length) % inTab.length];
  if (next) run("pane.focus", { pane: next.pane });
};
// Blocked before done, longest-waiting first.
const needsYou = () => {
  const waiting = agents()
    .filter((a) => !a.focused && (a.status === "blocked" || a.status === "done"))
    .sort((a, b) => (a.status === b.status ? (a.since ?? 0) - (b.since ?? 0) : a.status === "blocked" ? -1 : 1));
  if (waiting[0]) run("pane.focus", { pane: waiting[0].pane });
  else notify({ title: "Nothing needs you" });
};
// ar-space records the space shown before this one.
const lastSpace = () => {
  const id = shared("ar.space")?.previous;
  if (id) run("space.select", { id });
};
// hm picks a directory and shows or makes its space. Resolves with its terminal.
const hm = async (cx) => {
  const started = await hc(["run", "--json", "--bg", "--rm", "--no-parent", "--cwd", home(), "--", "hm"]);
  const { address } = JSON.parse(started.stdout);
  // The app learns of a new terminal a moment after the core starts it.
  for (let tries = 0; tries < 30 && !terminals().some((t) => t.address === address); tries++) {
    await new Promise((done) => cx.timer.after(100, done));
  }
  return address;
};
// A dialog gives its terminal the keyboard and closes when the terminal ends; a peek does neither.
const showTerminal = (terminal) => openOverlay({ kind: "dialog", modal: true, width: 0.8, height: 0.8,
  layout: { type: "column", children: [{ type: "block", content: { terminal } }] } });

const DIRECTIONS = { h: "left", j: "down", k: "up", l: "right", left: "left", down: "down", up: "up", right: "right" };
const LABELS = { prefix: "ctrl+b …", resize: "resize  h j k l", busy: "…" };
const HUNK = [review, sendReview, upload, reveal];

// Looked up by keystroke ("shift-s"), then by the character typed ("%"). The TUI's
// defaults count too: config.toml lists only what differs from them.
const KEYS = {
  "ctrl-b": cmd("terminal.send_key", { keys: "ctrl-b" }),
  "shift-s": cmd("app.settings"),
  "?": cmd("app.help"),
  d: cmd("window.close"),
  s: cmd("mod.open", { name: "ar-picker" }),
  g: cmd("mod.open", { name: "picker" }),
  b: cmd("layout.toggle", { id: "sidebar" }),
  f: hm,
  e: cmd("mod.open", { name: "herdr-nvim" }),
  "shift-e": cmd("herdr-nvim.pick"),
  "shift-h": review,
  "shift-r": sendReview,
  u: upload,
  v: reveal,

  "shift-g": worktree("new", { width: 440, height: 260 }),
  "shift-t": worktree("open", { width: 560, height: 480 }),
  "shift-d": worktree("remove", { width: 440, height: 260 }),

  "]": cmd("agent.next"),
  "\\": cmd("agent.prev"),
  w: needsYou,

  '"': cmd("pane.split", { direction: "down" }),
  "%": cmd("pane.split", { direction: "right" }),
  z: cmd("pane.zoom"),
  ";": cyclePane(1),
  o: cyclePane(1),
  tab: cyclePane(1),
  "shift-tab": cyclePane(-1),
  h: go("left"),
  j: go("down"),
  k: go("up"),
  l: go("right"),
  "shift-o": cmd("pane.rename"),

  c: cmd("tab.new"),
  ",": cmd("tab.rename"),
  "&": cmd("tab.close"),
  p: cmd("tab.prev"),
  n: cmd("tab.next"),
  ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7, 8, 9].map((index) => [index, cmd("tab.select", { index })])),

  "shift-c": cmd("space.new"),
  "$": cmd("space.rename"),
  "shift-k": cmd("space.close"),
  "shift-p": cmd("space.prev"),
  "shift-n": cmd("space.next"),
  "shift-l": lastSpace,
};

export default class Prefix extends View {
  init(_props, cx) {
    this.mode = "prefix";
    this.handle = cx.focus_handle();
    this.handle.focus();
  }

  close() {
    closeOverlay(props()?.overlay);
  }

  enter(mode, cx) {
    this.mode = mode;
    cx.notify();
  }

  // Async work starts first: closing ends this copy's pending work.
  work(action, cx) {
    this.enter("busy", cx);
    cx.spawn(async (cx) => {
      const ask = await action().catch((error) => notify({ title: "hunk failed", body: String(error), level: "warning" }));
      if (!ask?.yes) return this.close();
      this.ask = { label: ask.label, yes: (cx) => this.work(ask.yes, cx) };
      this.enter("confirm", cx);
    });
  }

  key(e, cx) {
    cx.stop_propagation();
    const direction = DIRECTIONS[e.key];
    const arrow = direction && e.key.length > 1;
    if (this.mode === "copy") {
      if (this.copy.key(e)) cx.notify();
      else this.close();
    } else if (this.mode === "busy") {
    } else if (this.mode === "confirm") {
      if (e.key === "y") this.ask.yes(cx);
      else this.close();
    } else if (this.mode === "resize") {
      if (direction) run("pane.resize", { direction });
      else this.close();
    } else if (e.keystroke === "[") {
      const terminal = focused()?.terminal;
      if (!terminal) return this.close();
      this.copy = new CopyMode(terminal);
      this.enter("copy", cx);
    } else if (e.keystroke === "x") {
      this.ask = { label: "Kill? (y/n)", yes: () => (this.close(), run("pane.close")) };
      this.enter("confirm", cx);
    } else if (e.keystroke === "r") {
      this.enter("resize", cx);
    } else if (arrow && e.modifiers.control) {
      run("pane.resize", { direction });
      this.enter("resize", cx);
    } else if (arrow) {
      this.close();
      run("pane.resize", { direction });
    } else {
      const action = KEYS[e.keystroke] ?? KEYS[e.key_char];
      if (HUNK.includes(action)) return this.work(action, cx);
      // hm's dialog opens last, to hold the keyboard.
      if (action === hm) {
        return cx.spawn(async (cx) => {
          const terminal = await hm(cx).catch(() => null);
          this.close();
          if (terminal) showTerminal(terminal);
        });
      }
      this.close();
      action?.();
    }
  }

  render() {
    const t = theme();
    if (this.mode === "copy") this.copy.settle();
    return h_flex()
      .id("ar-prefix")
      .track_focus(this.handle)
      .on_key_down((e, cx) => this.key(e, cx))
      .size_full()
      .items_center()
      .justify_center()
      .bg(t.popover)
      .text_size(12)
      .text_color(this.mode === "confirm" ? t.blocked : t.muted)
      .child(this.mode === "copy" ? this.copy.label() : this.mode === "confirm" ? this.ask.label : LABELS[this.mode]);
  }
}
