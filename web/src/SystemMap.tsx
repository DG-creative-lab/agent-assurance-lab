import { useState } from "react";
import { ArrowDown, ArrowUp } from "lucide-react";

const comparisons = [
  {
    name: "Merchant change",
    region: "world",
    title: "Does a clearer listing help shoppers?",
    change: "The merchant adds the verified machine type to the product page.",
    fixed:
      "Match the product, shopper missions, collection method and scoring. Compare with unchanged listings.",
    measure:
      "Look for more suitable recommendations and check for harm to owners of incompatible machines. Measure delivery and satisfaction separately.",
  },
  {
    name: "New evidence",
    region: "knowledge",
    title: "What can Tess now establish?",
    change:
      "A dated manufacturer specification confirms that this exact variant fits the Original machine.",
    fixed:
      "Keep the captured answer, investigation tools and evaluation criteria fixed.",
    measure:
      "Tess can resolve compatibility. Why the assistant omitted the brand remains unknown.",
  },
  {
    name: "Harness change",
    region: "operations",
    title: "Does a different retrieval rule help?",
    change: "A candidate rule searches by variant ID as well as product name.",
    fixed:
      "Replay the same requests against the same knowledge, including the specification. Keep permissions and independent labels fixed.",
    measure:
      "Check how often Tess finds the right source, accepts a wrong variant or misses a valid one. Compare latency and cost on unseen cases.",
  },
];

function Contours({ inside = false }) {
  return (
    <svg
      className="worldContours"
      aria-hidden="true"
      viewBox="-100 -64 200 128"
      fill="none"
      stroke="currentColor"
    >
      {Array.from({ length: 17 }, (_, i) =>
        inside ? (
          <rect
            key={i}
            x={-53 + i * 1.9}
            y={-53 + i * 1.9}
            width={106 - i * 3.8}
            height={106 - i * 3.8}
            rx={15 - i * 0.45}
            transform={`rotate(${i * 2.2})`}
          />
        ) : (
          <ellipse
            key={i}
            rx={91 - i * 1.45}
            ry={29 + i * 1.65}
            transform={`rotate(${i * 2 - 22})`}
          />
        ),
      )}
    </svg>
  );
}

export default function SystemMap() {
  const [selected, choose] = useState(comparisons[1]);
  if (!selected) return null;
  return (
    <section
      className="orderMap"
      data-selected={selected.region}
      aria-label="Three orders of learning"
    >
      <small>Target architecture · Fictional example</small>
      <p className="mapIntro">
        A shopper asks for decaf pods for an Original machine. The AI assistant
        leaves a brand out. What could Tess learn?
      </p>
      <div
        className="switcher"
        role="group"
        aria-label="Compare one change at a time"
      >
        {comparisons.map((c) => (
          <button
            key={c.region}
            aria-pressed={selected === c}
            onClick={() => choose(c)}
          >
            {c.name}
          </button>
        ))}
      </div>
      <p className="mapChange" aria-live="polite">
        <strong>Change</strong> {selected.change}
      </p>
      <div className="mapWorld mapRegion">
        <div>
          <h2>
            <span>01</span> The commercial world
          </h2>
          <p>
            Shoppers, AI assistants, brands and merchants interact through
            products, offers, listings and feeds. Only part of that activity is
            visible.
          </p>
        </div>
        <Contours />
      </div>
      <div className="mapBridge">
        <span>
          <ArrowDown /> Observations
        </span>
        <span>
          <ArrowUp /> Approved actions
        </span>
      </div>
      <div className="harnessFrame">
        <div className="mapOperations mapRegion">
          <h2>
            <span>03A</span> Operational harness
          </h2>
          <p>
            Permissions, sampling, retrieval, models and tools shape the
            evidence Tess can use.
          </p>
        </div>
        <div className="mapKnowledge mapRegion">
          <div>
            <h2>
              <span>02</span> Tess’s world model
            </h2>
            <p>
              Tess connects shopper needs to product capabilities. She compares
              evidence with brand guidance, tracks uncertainty and proposes
              tests.
            </p>
          </div>
          <Contours inside />
        </div>
        <div className="mapBridge">
          <span>
            <ArrowDown /> Traces
          </span>
          <span>
            <ArrowUp /> Approved versions
          </span>
        </div>
        <div className="mapGate">
          <h2>
            <span>03B</span> Evaluation and governance
          </h2>
          <p>
            Independent tests, human approval and rollback govern changes to the
            harness.
          </p>
        </div>
      </div>
      <section className="mapTrial" aria-live="polite" aria-atomic="true">
        <small>Test design · {selected.name}</small>
        <h2>{selected.title}</h2>
        <dl>
          <dt>Control</dt>
          <dd>{selected.fixed}</dd>
          <dt>Check</dt>
          <dd>{selected.measure}</dd>
        </dl>
      </section>
      <details>
        <summary>What Tess can do today</summary>
        <p>
          In a project, record an observation, check a claim against dated files
          and save a prediction. Validation memory keeps feedback and retests.
          Replay highlights changes and disagreements.
        </p>
        <p>
          The map shows the proposed architecture. Automatic knowledge revision,
          external interventions and governed releases are future capabilities.
          This example uses no project data and runs no tools.
        </p>
      </details>
    </section>
  );
}
