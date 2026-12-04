// Copy mode (the TUI's prefix+[): vi keys over the app's selection commands. The
// selection's moving end is the cursor. Until v or V anchors it, settle() collapses
// the selection back to that one cell after each move.

import { run, terminals } from "herdr";

const MOTIONS = {
  h: "left", j: "down", k: "up", l: "right",
  left: "left", down: "down", up: "up", right: "right",
  0: "line_start", home: "line_start", "$": "line_end", end: "line_end",
  g: "home", "shift-g": "end",
  "ctrl-u": "page_up", pageup: "page_up", "ctrl-d": "page_down", pagedown: "page_down",
};

export class CopyMode {
  constructor(terminal) {
    this.terminal = terminal;
    this.visual = null; // null, "cell" or "line"
    run("terminal.select", { terminal, at: "cursor" });
  }

  selection() {
    return terminals().find((t) => t.address === this.terminal)?.selection ?? null;
  }

  label() {
    return this.visual === "line" ? "copy · line" : this.visual ? "copy · visual" : "copy  v V y";
  }

  // From render, so reading the selection re-renders when it changes.
  settle() {
    const s = this.selection();
    if (!this.visual && s && (s.start.row !== s.end.row || s.start.col !== s.end.col)) {
      run("terminal.select", { terminal: this.terminal, at: s.end });
    }
  }

  move(direction) {
    const { terminal } = this;
    const rows = { up: -1, down: 1 }[direction];
    // Whole rows need exact endpoints: adjust_selection moves by cells.
    if (this.visual === "line" && rows) {
      this.row = Math.max(0, this.row + rows);
      run("terminal.select", { terminal, at: this.anchor, to: { row: this.row, col: this.anchor.col }, mode: "line" });
    } else {
      run("terminal.adjust_selection", { terminal, direction });
    }
  }

  // False once copy mode is over.
  key(e) {
    const { terminal } = this;
    const direction = MOTIONS[e.keystroke] ?? MOTIONS[e.key_char];
    if (direction) {
      this.move(direction);
      return true;
    }
    switch (e.keystroke) {
      case "v":
        this.visual = this.visual === "cell" ? null : "cell";
        return true;
      case "shift-v": {
        const cursor = this.selection()?.end;
        if (!cursor) return true;
        this.visual = "line";
        this.anchor = cursor;
        this.row = cursor.row;
        run("terminal.select", { terminal, at: cursor, mode: "line" });
        return true;
      }
      case "y":
      case "enter":
        run("terminal.copy");
        run("terminal.clear_selection", { terminal });
        return false;
      case "escape":
      case "q":
        run("terminal.clear_selection", { terminal });
        return false;
      default:
        return true;
    }
  }
}
