import { present } from "./features/lab/schema";
import type { LabApi } from "./features/lab/viewer";
import { validate } from "./shared/api";
import { routes, type RouteResult } from "./features/lab/simulations";
import { useEffect, useState } from "react";

export default function Routing({ api }: { api: LabApi }) {
  const [budget, setBudget] = useState(80);
  const [result, setResult] = useState<RouteResult | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    api("routes", { budget })
      .then((data) => {
        if (active) setResult(validate(routes, data));
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, [api, budget]);
  if (failed)
    return <p>Source comparison unavailable. Both methods must be enabled.</p>;
  if (!result) return null;
  const { baseline, alternative, checks, offers, nominated, adopt } = result;
  const gain = alternative.hours - baseline.hours;
  return (
    <section className="routes">
      <div className="kicker">01　Source selection</div>
      <h2>Which search helps the shopper?</h2>
      <p>
        Find the longest-lasting headphones within budget. Both routes start at
        the marketplace. Only the second source changes.
      </p>
      <div className="budget">
        <strong>Item budget</strong>
        <div>
          {[35, 45, 55, 70, 80].map((n) => (
            <button
              type="button"
              key={n}
              aria-pressed={n === budget}
              onClick={() => setBudget(n)}
            >
              £{n}
            </button>
          ))}
        </div>
      </div>
      <div aria-live="polite" aria-busy={result.budget !== budget}>
        {[baseline, alternative].map((r) => (
          <div className="route" key={r.sources[1]}>
            <div>
              <strong>{r.sources[1]}</strong>
              <small>
                {r.delivered.length} found · {r.retained.length} affordable
              </small>
            </div>
            <div className="track">
              <div style={{ width: (r.hours / 36) * 100 + "%" }} />
            </div>
            <strong>{r.hours} h</strong>
          </div>
        ))}
        <h3>
          {gain === 0
            ? "Same battery life."
            : "Specialist search gives " +
              Math.abs(gain) +
              (gain > 0 ? " more" : " fewer") +
              " hours."}
        </h3>
        <p>
          At £{result.budget}, the index route chooses {baseline.choice} (£
          {present(offers[baseline.choice]).price}) and the specialist route
          chooses {alternative.choice} (£
          {present(offers[alternative.choice]).price}). The best affordable pair
          in this market lasts {present(offers[baseline.best]).hours} hours.
        </p>
        <div className="testdecision">
          <strong>
            {adopt
              ? "Test the change on more missions."
              : nominated
                ? "Keep the change local."
                : "Keep the index for this mission."}
          </strong>
          <p>
            {nominated
              ? "A universal switch would hurt other shoppers. "
              : "The specialist route has no advantage here. "}
            Separate budget checks show battery life with the index and then the
            specialist.
          </p>
          {checks.map((c) => (
            <span key={c.budget}>
              £{c.budget} budget　{c.before} h → {c.after} h
            </span>
          ))}
        </div>
      </div>
      <details>
        <summary>Inspect the offers and selection rule</summary>
        <p>
          Each source returns its entire list at equal cost. Deduplicate by
          offer ID, exclude unaffordable items and pick the longest battery
          life. The full market is known only in this simulation.
        </p>
        {Object.entries(result.source_map).map(([s, ids]) => (
          <p key={s}>
            {s} · {ids.join(", ")}
          </p>
        ))}
        <table>
          <thead>
            <tr>
              <th>Offer</th>
              <th>Price</th>
              <th>Battery</th>
              <th>Affordable</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(offers).map(([key, v]) => (
              <tr key={key}>
                <td>{key}</td>
                <td>£{v.price}</td>
                <td>{v.hours} h</td>
                <td>{baseline.feasible.includes(key) ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
