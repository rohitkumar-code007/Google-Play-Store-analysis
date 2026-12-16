import json
from pathlib import Path

import streamlit as st


DASHBOARD_TEMPLATE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Google Play installs</title>
<style>
  body { margin: 0; background: #f7f9fc; color: #17263b; font: 16px system-ui, sans-serif; }
  main { max-width: 800px; margin: auto; padding: 32px 16px; }
  h1 { margin: 0 0 8px; font-size: clamp(24px, 4vw, 36px); }
  p { margin: 8px 0; }
  small { color: #475569; }
  #chart { width: min(100%, 640px); display: block; margin: auto; }
  #chart path { cursor: pointer; }
  #chart path:focus { outline: none; stroke: #17263b; stroke-width: 4; }
  #chart text { pointer-events: none; }
  #legend { display: flex; gap: 10px 22px; flex-wrap: wrap; align-items: center; margin: 14px 0; }
  #scale { display: inline-block; width: 100px; height: 10px; border-radius: 4px; background: linear-gradient(90deg, hsl(235 68% 46%), hsl(145 68% 46%)); }
  #highlight { display: inline-block; width: 12px; height: 12px; border: 2px solid #da9d16; vertical-align: middle; }
  #details { min-height: 3em; }
  button { font: inherit; padding: 6px 12px; }
</style>
<main>
  <p id="availability">Chart hours are 6:00–8:00 PM IST.</p>
  <section id="sunburst" hidden>
    <h1>Google Play installs</h1>
    <p><small>Select a segment to drill down. Hover or focus to see its metrics.</small></p>
    <div id="legend">
      <span>Weighted rating&nbsp; 4.0 <span id="scale"></span> 5.0</span>
      <span><span id="highlight"></span> Over 1 million installs</span>
    </div>
    <button id="up" type="button" hidden>Up one level</button>
    <svg id="chart" viewBox="0 0 640 640" role="group" aria-label="Category, app type and rating band by installs"></svg>
    <p id="details" aria-live="polite"></p>
  </section>
</main>
<script>
const nodes = __NODES__;
const byId = new Map(nodes.map(node => [node.id, node]));
const children = new Map();
for (const node of nodes) {
  if (!children.has(node.parent)) children.set(node.parent, []);
  children.get(node.parent).push(node);
}
for (const siblings of children.values()) siblings.sort((a, b) => b.installs - a.installs);

const section = document.getElementById("sunburst");
const availability = document.getElementById("availability");
const chart = document.getElementById("chart");
const details = document.getElementById("details");
const up = document.getElementById("up");
const integer = new Intl.NumberFormat("en-IN");
const ist = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Kolkata", hour: "2-digit", hourCycle: "h23"
});
const turn = 2 * Math.PI;
let focus = "";

function svg(name, attributes, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text) element.textContent = text;
  return element;
}

function point(radius, angle) {
  return [320 + radius * Math.sin(angle), 320 - radius * Math.cos(angle)];
}

function sector(start, end, inner, outer) {
  end = Math.min(end, start + turn - 0.00001);
  const large = Number(end - start > Math.PI);
  return [
    "M", ...point(outer, start), "A", outer, outer, 0, large, 1, ...point(outer, end),
    "L", ...point(inner, end), "A", inner, inner, 0, large, 0, ...point(inner, start), "Z"
  ].join(" ");
}

function summary(node) {
  return node
    ? node.label + " · " + integer.format(node.installs) + " installs · " +
      node.rating.toFixed(3) + " weighted rating · " + integer.format(node.reviews) +
      " reviews · " + node.share.toFixed(2) + "% of parent"
    : "Top five eligible categories";
}

function render() {
  chart.replaceChildren();
  up.hidden = !focus;
  details.textContent = summary(byId.get(focus));
  const layers = ({ "": 3 })[focus] ?? (byId.get(focus).parent ? 1 : 2);
  const ring = (306 - 70) / layers;
  const labels = [];

  function draw(parent, start, end, depth) {
    const siblings = children.get(parent) ?? [];
    const total = siblings.reduce((sum, node) => sum + node.installs, 0);
    let angle = start;
    for (const node of siblings) {
      const next = angle + (end - start) * node.installs / total;
      const inner = 70 + ring * depth;
      const outer = inner + ring;
      const canDrill = children.has(node.id);
      const path = svg("path", {
        d: sector(angle, next, inner, outer),
        fill: "hsl(" + (235 - 90 * (node.rating - 4)) + " 68% 46%)",
        stroke: node.installs > 1000000 ? "#da9d16" : "#f7f9fc",
        "stroke-width": node.installs > 1000000 ? 2.5 : 1,
        tabindex: 0, role: canDrill ? "button" : "img", "aria-label": summary(node)
      });
      path.append(svg("title", {}, summary(node)));
      path.addEventListener("pointerenter", () => { details.textContent = summary(node); });
      path.addEventListener("focus", () => { details.textContent = summary(node); });
      if (canDrill) {
        const drill = () => { focus = node.id; render(); up.focus(); };
        path.addEventListener("click", drill);
        path.addEventListener("keydown", event => {
          if (event.key === "Enter" || event.key === " ") { event.preventDefault(); drill(); }
        });
      }
      chart.append(path);
      const midpoint = (angle + next) / 2;
      const center = (inner + outer) / 2;
      if ((next - angle) * center > node.label.length * 7 + 15) {
        const [x, y] = point(center, midpoint);
        let rotation = midpoint * 180 / Math.PI;
        if (rotation > 90 && rotation < 270) rotation += 180;
        labels.push(svg("text", {
          x, y, transform: "rotate(" + rotation + " " + x + " " + y + ")",
          fill: "white", "font-size": 14, "text-anchor": "middle", "dominant-baseline": "central"
        }, node.label));
      }
      draw(node.id, angle, next, depth + 1);
      angle = next;
    }
  }

  draw(focus, 0, turn, 0);
  chart.append(...labels);
  chart.append(svg("text", {
    x: 320, y: 320, fill: "#17263b", "font-size": 16,
    "text-anchor": "middle", "dominant-baseline": "central"
  }, integer.format(byId.get(focus)?.installs ??
     children.get("")?.reduce((sum, node) => sum + node.installs, 0) ?? 0)));
}

up.addEventListener("click", () => {
  focus = byId.get(focus).parent;
  render();
  if (!focus) chart.querySelector("path")?.focus();
});

function syncVisibility(now = new Date()) {
  const hour = Number(ist.format(now));
  const visible = hour >= 18 && hour < 20;
  if (visible && section.hidden) render();
  if (!visible && !section.hidden) {
    chart.replaceChildren();
    details.textContent = "";
    focus = "";
  }
  section.hidden = !visible;
  availability.hidden = visible;
}
syncVisibility();
setInterval(syncVisibility, 1000);
document.addEventListener("visibilitychange", () => syncVisibility());
</script>
</html>
"""


def main():
    st.set_page_config(page_title="Play Store Analytics", layout="centered")
    data_path = Path(__file__).with_name("sunburst-data.json")
    if not data_path.is_file():
        st.error("Run code.ipynb to export sunburst-data.json, then reload the dashboard.")
        return

    try:
        nodes = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        st.error(f"Could not load chart data. Rerun code.ipynb. Details: {error}")
        return
    if not nodes:
        st.info("No apps meet the eligibility conditions.")
        return

    payload = json.dumps(nodes, ensure_ascii=False).replace("<", "\\u003c")
    st.iframe(
        DASHBOARD_TEMPLATE.replace("__NODES__", payload),
        height="content",
        alt="Interactive app installs sunburst",
    )


if __name__ == "__main__":
    main()
