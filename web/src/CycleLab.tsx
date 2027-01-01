import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import { ArrowDown, ArrowUp, ChevronRight } from "lucide-react";
import "./cycle.css";

const stages = [
  {
    name: "Observe",
    today:
      "Save a shopper question, answer, citations and dated merchant evidence.",
    target:
      "Sample fresh journeys and verify the shopper’s outcome after a change.",
    change:
      "Change what is captured when the original record lacks a decisive fact. A price and a button alone cannot confirm stock for a specific variant.",
    guard:
      "Preserve the original observation, source, market, time and permissions.",
    view: "merchant",
    link: "Merchant study",
  },
  {
    name: "Check evidence",
    today:
      "Select up to two scoped passages. Replay requirements offline on six paired claims.",
    target:
      "Identify required facts before reading. Fetch missing evidence within budget or ask for context.",
    change:
      "If the saved page has a detail that the reader missed, test retrieval and passage selection. Compare the same reader on identical snapshots. Check which reviews a shortcut removes.",
    guard:
      "Keep variants and markets separate. A fuller passage can still contain conflicting facts.",
    view: "completeness",
    link: "Completeness",
  },
  {
    name: "Read and decide",
    today:
      "Decisive reads require an exact quote. Rules decide whether to continue, ask or review.",
    target:
      "Detect unstable interpretations and route riskier claims for additional verification.",
    change:
      "If identical evidence leads to different answers, check definitions first. Test a terminology rule or a revision to the reading skill only after settling what counts as evidence.",
    guard:
      "Preserve quotes and failed attempts. Repetition alone cannot determine truth.",
    view: "repeats",
    link: "Repeatability",
  },
  {
    name: "Adjudicate",
    today:
      "Two independent forms and a third decision can be compared offline. Human decisions are pending.",
    target:
      "Authenticate reviewers and version approved labels. Route disputed cases back to investigation.",
    change:
      "If reviewers disagree about whether “classic” implies “Original”, refine the evidence standard and obtain a manufacturer mapping. Record unresolved cases separately.",
    guard:
      "Keep opinions independent of model predictions. Never silently rewrite an earlier label.",
    view: "challenges",
    link: "Challenge cases",
  },
  {
    name: "Test one change",
    today:
      "Replay one change at a time to the model, skill or routing rules. For passage reading, compare manual and GEPA proposals.",
    target:
      "Choose one component to change, then run repeated trials on unseen merchants with the others fixed.",
    change:
      "Test the component implicated by the evidence. GEPA proposes instruction changes only. A retrieval change needs a separate experiment. Keep related examples in one split.",
    guard:
      "Freeze evaluation criteria, budget, model, inputs and held-out sample before scoring.",
    view: "substitutions",
    link: "Models, skills and rules",
  },
  {
    name: "Release and learn",
    today:
      "Paired holdout checks can block release. A local operator can approve or roll back an eligible revision.",
    target:
      "Stage a scoped rollout, monitor shopper outcomes and regressions, then send failures back to observation.",
    change:
      "If a candidate loses a previously correct case, hold it. If live performance deteriorates, investigate and roll back. Change thresholds only in a new protocol with fresh evidence.",
    guard:
      "The optimiser cannot approve a release. Check the verified comparison for the historical decision and Releases for the active version.",
    view: "skills",
    link: "Release criteria",
  },
];

export default function CycleLab({ setStudy }: Pick<Controls, "setStudy">) {
  const [index, select] = useState(1);
  return (
    <section className="memoryLab">
      <h2>How Tess learns from a disputed claim</h2>
      <p>
        Choose a step to see what can change and what must stay fixed. Today an
        operator connects these studies. The proposed loop would carry evidence
        between them.
      </p>
      <div className="cycleHead">
        <span>Today · local pilot</span>
        <span>Intended workflow</span>
      </div>
      <ol className="cycleStages">
        {stages.map((s, i) => (
          <li key={s.name}>
            <button
              className="cycleStep"
              aria-expanded={index === i}
              aria-controls={"stage-" + i}
              onClick={() => select(index === i ? -1 : i)}
            >
              <span className="stepNumber">
                {String(i + 1).padStart(2, "0")}
                {i !== stages.length - 1 && <ArrowDown size={15} />}
              </span>
              <span className="stepBody">
                <strong>
                  {s.name}
                  <ChevronRight size={16} />
                </strong>
                <span className="stepColumns">
                  <span>
                    <small>Today</small>
                    {s.today}
                  </span>
                  <span>
                    <small>Intended</small>
                    {s.target}
                  </span>
                </span>
              </span>
            </button>
            <div id={"stage-" + i} hidden={i !== index} className="stageNote">
              <p>
                <b>What can change</b> · {s.change}
              </p>
              <p>
                <b>Safeguard</b> · {s.guard}
              </p>
              <button onClick={() => setStudy(s.view)}>{s.link} →</button>
            </div>
          </li>
        ))}
      </ol>
      <button
        className="cycleBack"
        onClick={() => {
          select(0);
          document.querySelector<HTMLElement>(".cycleStep")?.focus();
        }}
      >
        <ArrowUp size={16} /> Back to observation
      </button>
    </section>
  );
}
