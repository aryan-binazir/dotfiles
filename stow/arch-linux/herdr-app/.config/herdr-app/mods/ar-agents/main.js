// The sidebar's agents list: Herdr's sheet-side "agents" part with the TUI's two-line
// rows (config.toml [ui.sidebar.agents]). agents.js and sidebar.js are copies of
// sheet-side's; only AgentList.row differs. It also records the space shown before
// this one, for ar-prefix's last-space key: no other mod of ours is always running.

import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, checking, focused, layout, openOverlay, setShared, shared, theme } from "herdr";
import { AgentList, groupedBySpace } from "./agents.js";
import { SIDEBAR, DEFAULT_SIDEBAR_WIDTH, expanded, findNode, toggleSidebar } from "./sidebar.js";

function recordSpace() {
  const now = focused()?.space;
  const seen = shared("ar.space") ?? {};
  if (now && now !== seen.current) setShared("ar.space", { current: now, previous: seen.current });
}

export default class ArAgents extends View {
  init(_props, cx) {
    this.agents = new AgentList(cx, !checking());
  }

  title(t) {
    const list = agents();
    const needs = groupedBySpace() ? list.filter(a => a.status === "blocked").length : 0;
    return h_flex().gap(6).items_center().child("Agents")
      .when(list.length > 0, el => el.child(div().text_color(t.dim).opacity(0.8).child(String(list.length))))
      .when(needs > 0, el => el.child(div().text_color(t.blocked).child(`${needs} ${needs === 1 ? "needs" : "need"} you`)));
  }

  render() {
    recordSpace();
    const t = theme();
    const narrow = !expanded(findNode(layout(), SIDEBAR.id)?.size?.px ?? DEFAULT_SIDEBAR_WIDTH);
    const grouped = groupedBySpace();
    const sort = h_flex().id("ar-agent-sort").size(26).flex_none().items_center().justify_center().rounded(7)
      .text_color(t.dim).hover(s => s.bg(t.hover).text_color(t.foreground)).cursor_pointer()
      .tooltip(`Sort agents: ${grouped ? "Grouped by space" : "Priority"}`)
      .on_click(() => openOverlay({ mod: "agents", kind: "popup", width: 200, height: 140, props: { sortMenu: true } }))
      .child(svg(`mods/workspace-chrome/${grouped ? "layers" : "clock"}.svg`).size(15).flex_none());
    return v_flex().size_full().min_h(0).text_size(13)
      .when(!narrow, el => el.child(h_flex().h(30).flex_none().px(8).mx(8).mt(6).items_center().justify_between()
        .text_size(11.5).font_medium().text_color(t.dim).child(this.title(t)).child(sort)))
      .when(!narrow && agents().length === 0, el => el.child(div().px(16).text_size(12).line_height("18px").text_color(t.dim)
        .child("Agents show up here once they report their status.")))
      .child(v_flex().id("ar-agents").flex_1().min_h(0).px(narrow ? 0 : 8)
        .overflow_y_scrollbar().mode("hover").children(this.agents.rows(t, narrow)))
      .when(narrow, el => el.child(h_flex().h(28).flex_none().items_center().justify_center()
        .child(div().id("ar-agents-expand").text_color(t.dim).hover(s => s.text_color(t.foreground)).tooltip("Expand sidebar")
          .on_click(toggleSidebar).child("»"))));
  }
}
