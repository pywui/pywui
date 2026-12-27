import { useLayoutEffect, useRef } from "react";
import type { Shot, Tracker } from "./tracker";
import type { Box } from "./useEyes";

/** `Ada 84 %`; `Unknown 9 %` for a face that is like nobody known. */
export function label({ id, text, match }: Box) {
  if (!id || !match) return text;
  return `${text || "Unknown"} ${Math.round(match * 100)} %`;
}

type Props = { tracker: Tracker | undefined; shot: Shot | undefined; boxes: Box[]; names: boolean; mirror: boolean };

/** The boxes. React makes them; the tracker moves them, 30 times per second. */
export default function Marks({ tracker, shot, boxes, names, mirror }: Props) {
  const place = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    if (!tracker) return;
    tracker.draw = (all) => {
      const lines = place.current!.querySelectorAll("g");
      const labels = place.current!.querySelectorAll("span");
      all.forEach((corners, i) => {
        const points = corners.map(([x, y]) => [mirror ? 1 - x : x, y]);
        const text = points.map((p) => p.join()).join(" ");
        for (const line of lines[i]?.children ?? []) line.setAttribute("points", text);
        if (!labels[i]) return;
        labels[i].style.left = `${Math.max(0, Math.min(...points.map((p) => p[0]))) * 100}%`;
        labels[i].style.top = `${Math.max(0, Math.min(...points.map((p) => p[1]))) * 100}%`;
      });
    };
    tracker.show(shot, boxes);
  }, [tracker, shot, boxes, mirror]);

  return (
    <div ref={place} className="marks" aria-hidden="true">
      <svg viewBox="0 0 1 1" preserveAspectRatio="none">
        {boxes.map((_, i) => (
          <g key={i}>
            <polygon className="edge" />
            <polygon />
          </g>
        ))}
      </svg>
      {names &&
        boxes.map((box, i) => (
          <span key={i} hidden={!label(box)}>
            {label(box)}
          </span>
        ))}
    </div>
  );
}
