// The ten areas at their real positions. A bigger circle is a better score.
import { town, useApp } from "../core.jsx";

const LAB = { Hasthampatti: [1, 0], Fairlands: [0, -1], Swarnapuri: [-1, 0], Alagapuram: [0, -1], "New Bus Stand": [0, 1], Shevapet: [-1, 0], Gugai: [1, 0] };
export function AreaMap({ rows, pick, onPick }) {
  const { t } = useApp(), lats = rows.map(r => r.lat), lons = rows.map(r => r.lon), k = Math.cos((11.66 * Math.PI) / 180);
  const x0 = Math.min(...lons), x1 = Math.max(...lons), y0 = Math.min(...lats), y1 = Math.max(...lats), scale = Math.min(520 / ((x1 - x0) * k), 440 / (y1 - y0));
  const pos = r => [(r.lon - (x0 + x1) / 2) * k * scale + 350, ((y0 + y1) / 2 - r.lat) * scale + 280];
  const km = scale / 110.6, at = [350, 280]; // one degree north is about 110.6 km
  return <svg className="areaMap" viewBox="-40 10 780 540" role="group" aria-label={t("Map of ten areas. Bigger circles score higher.", "பத்துப் பகுதிகளின் வரைபடம்.")}>
    <g className="far">{[2, 4].map(n => <g key={n}><circle cx={at[0]} cy={at[1]} r={n * km} /><text x={at[0]} y={at[1] + n * km - 7}>{n} km</text></g>)}</g>
    {[...rows].reverse().map(r => { const [x, y] = pos(r), R = 12 + r.score * 0.17, [lx, ly] = LAB[r.name] || [0, 1], on = pick === r.name; return <g key={r.name} role="button" tabIndex={0} aria-pressed={on} aria-label={`${town(r.name, t)}, ${r.score}`} className={on ? "on" : ""} onClick={() => onPick(r.name)} onKeyDown={e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(r.name); } }}>
      <circle cx={x} cy={y} r={R} /><text x={x} y={y + 6} className="n">{r.score}</text><text x={x + lx * (R + 9)} y={ly ? (ly > 0 ? y + R + 22 : y - R - 9) : y + 6} style={{ textAnchor: ["end", "middle", "start"][lx + 1] }}>{town(r.name, t)}</text></g>; })}
    <g className="north"><path d="M712 52l-7 16 7-4 7 4z" /><text x="712" y="42">N</text></g></svg>;
}
