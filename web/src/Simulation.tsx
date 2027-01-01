import { useEffect, useState } from "react";
import { state, save } from "./shared/format";
import { validate } from "./shared/api";
import { lab, type Cases } from "./features/lab/simulations";
import type { LabApi } from "./features/lab/viewer";
import Routing from "./Routing";
import Consideration from "./Consideration";
function SingleCases({ api }: { api: LabApi }) {
  const [rows, setRows] = useState<Cases>([]),
    [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api("lab")
      .then((data) => {
        if (active) setRows(validate(lab, data));
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [api]);
  return (
    <>
      {error && <div role="alert">{error}</div>}
      <Routing api={api} />
      <div className="kicker">02　Recommendation and handoff</div>
      {[...new Set(rows.map((r) => r.category))].map((name) => (
        <section key={name}>
          <h3>{name}</h3>
          <p>{rows.find((r) => r.category === name)?.mission} · Target A</p>
          {rows
            .filter((r) => r.category === name)
            .map((r) => (
              <details key={r.condition}>
                <summary>
                  {r.condition}
                  <span>{r.title}</span>
                </summary>
                <p>
                  Delivered {r.delivered.join(", ")} · Chose {r.chosen} · Opened{" "}
                  {r.opened}
                </p>
                <p>
                  Target included · {state(r.included, "Yes", "No")}　 Fit ·{" "}
                  {state(r.fit, "Yes", "No")}　 Variant ·{" "}
                  {state(r.handoff, "Matches", "Differs")}
                </p>
                <p>
                  Conditional recommendation ·{" "}
                  {r.eligible
                    ? r.matches + "/" + r.eligible
                    : "Unavailable (0 eligible)"}
                </p>
                {Object.entries(r.offers).map(([k, v]) => (
                  <div key={k}>
                    {k}　{Object.values(v).join(" / ")}
                  </div>
                ))}
                <p>
                  {r.owner} · {r.retest}
                </p>
                <p>{r.recheck}</p>
              </details>
            ))}
        </section>
      ))}
    </>
  );
}

export default function Simulation({
  api,
  study,
}: {
  api: LabApi;
  study: string;
}) {
  return study === "single" ? (
    <SingleCases api={api} />
  ) : (
    <Consideration api={api} save={save} />
  );
}
